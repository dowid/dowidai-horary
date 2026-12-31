"""Opt-in aggregate reporting. Never accept arbitrary event labels or URLs."""
import os
import re
import secrets
from typing import Literal

import psycopg
from fastapi import APIRouter,Request,Response
from pydantic import BaseModel,Field
import calculator_stats
import storage

router=APIRouter()

def migrate(db):
    db.execute("""CREATE TABLE IF NOT EXISTS journey_events (
        created timestamptz not null default now(),
        visitor text not null, is_test boolean not null, page text not null,
        article text not null, language text not null, country text not null,
        step text not null, duration integer, reason text not null)""")
    db.execute("ALTER TABLE journey_events ADD COLUMN IF NOT EXISTS ai_service text")
    db.execute("CREATE INDEX IF NOT EXISTS journey_time ON journey_events(created)")

class Event(BaseModel):
    page:str=Field(max_length=96)
    step:Literal['open','start','submit','answer','fail','read','voice_started','voice_completed','voice_failed','voice_submitted','voice_cancelled']
    duration:int|None=Field(default=None,ge=0,le=3600000)
    reason:Literal['','validation','limit','network','service','quota','provider','format','other']=''

@router.delete('/api/journey')
def forget():
    response=Response(status_code=204)
    response.delete_cookie('ah_stats',path='/api/journey')
    return response

@router.post('/api/journey')
def collect(request:Request, body:Event):
    from i18n import LANGUAGES
    from editorial import extra_articles
    from seo import PATHS
    response=Response(status_code=204)
    mode=request.headers.get('x-calculator-analytics')
    if mode not in ('live','test') or not storage.database_url() or not os.getenv('SESSION_SECRET'):
        return response
    parts=body.page.split('/')
    if len(parts)<2 or parts[0] or parts[1] not in LANGUAGES:
        return response
    lang=parts[1]
    path=body.page[len(lang)+1:]
    if path not in PATHS and path not in ('/articles/'+s for s in extra_articles(lang)):
        return response
    source,article=calculator_stats.attribution(request.headers)
    service=source if source in calculator_stats.AI_SERVICES else None
    country=request.headers.get('x-vercel-ip-country','')
    if not re.fullmatch('[A-Z]{2}',country):country='?'
    token=request.cookies.get('ah_stats','')
    if not re.fullmatch('[a-f0-9]{32}',token):
        token=secrets.token_hex(16)
        response.set_cookie('ah_stats',token,httponly=True,secure=bool(os.getenv('VERCEL')),samesite='strict',max_age=31*86400,path='/api/journey')
    test=mode=='test' or os.getenv('VERCEL_ENV')!='production'
    try:
        with storage.connect() as db:
            db.execute("""INSERT INTO journey_events
                (visitor,is_test,page,article,language,country,step,duration,reason,ai_service)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                (calculator_stats.digest('journey',token),test,body.page,article or '',lang,country,
                body.step,body.duration,body.reason,service))
    except (psycopg.Error,RuntimeError):
        return Response(status_code=503)
    return response

def summary(db,scope,condition):
    retention=db.execute(f"""
        WITH days AS (SELECT DISTINCT owner,(created AT TIME ZONE 'UTC')::date AS day
          FROM reports WHERE {condition}),
        firsts AS (SELECT owner,min(day) AS first_day FROM days GROUP BY owner)
        SELECT n, count(firsts.owner) AS eligible, count(days.owner) AS returned
        FROM (VALUES (1),(7),(30)) AS delays(n)
        LEFT JOIN firsts ON first_day+n<(now() AT TIME ZONE 'UTC')::date
        LEFT JOIN days ON days.owner=firsts.owner AND days.day=first_day+n
        GROUP BY n ORDER BY n""").fetchall()
    result={'retention':retention,'groups':{},'available':False}
    if not db.execute("SELECT to_regclass('journey_events') AS tbl").fetchone()['tbl']:
        return result
    where={'live':'NOT is_test','test':'is_test','all':'TRUE'}[scope]
    result['voice']=db.execute(f"""
      SELECT step, count(*) AS events, count(distinct visitor) AS browsers
      FROM journey_events WHERE {where} AND created>=now()-interval '28 days'
      AND step LIKE 'voice_%' GROUP BY step ORDER BY step""").fetchall()
    rows=db.execute(f"""
      WITH events AS (SELECT * FROM journey_events WHERE {where}
            AND created>=now()-interval '28 days'),
      grouped AS (
        SELECT visitor,dimension,label,bool_or(step='open' AND (dimension<>'article' OR page=article)) AS opened,
          bool_or(step='start') AS started, bool_or(step='submit') AS submitted,
          bool_or(step='answer') AS answered,min(duration) FILTER(WHERE step='submit') AS delay,
          sum(duration) FILTER(WHERE step='read') AS reading,
          count(*) FILTER(WHERE step='fail') AS errors
        FROM events CROSS JOIN LATERAL (VALUES
          ('total','all'),('language',language),('article',nullif(article,'')),('country',country),
          ('ai_service',ai_service),('page',page),('error',CASE WHEN step='fail' THEN coalesce(nullif(reason,''),'other') END)
        ) AS labels(dimension,label)
        WHERE label IS NOT NULL GROUP BY visitor,dimension,label)
      SELECT dimension,label,count(*) FILTER(WHERE opened) AS opens,
        count(*) FILTER(WHERE opened AND started) AS starts,
        count(*) FILTER(WHERE opened AND submitted) AS submits,
        count(*) FILTER(WHERE opened AND answered) AS answers,
        sum(errors)::int AS errors, round(avg(delay)/1000,1) AS seconds_to_submit,
        round(avg(reading)/1000,1) AS seconds_read, count(reading) AS readers
      FROM grouped GROUP BY dimension,label ORDER BY opens DESC,answers DESC,label""").fetchall()
    for row in rows:
        result['groups'].setdefault(row['dimension'],[]).append(row)
    result['available']=True
    return result
