"""First-party, opt-in calculator counts. One row per successfully built chart."""
from datetime import datetime, timezone, timedelta
import hashlib
import hmac
import logging
import os
import secrets

import psycopg
import storage

START = '2026-12-21'
log = logging.getLogger(__name__)


def migrate(db):
    db.execute("""CREATE TABLE IF NOT EXISTS calculator_visits (
        chart_id TEXT PRIMARY KEY, visitor TEXT NOT NULL,
        built TIMESTAMPTZ NOT NULL DEFAULT now(), language TEXT NOT NULL,
        is_test BOOLEAN NOT NULL, marked_test BOOLEAN NOT NULL DEFAULT FALSE, png TIMESTAMPTZ, svg TIMESTAMPTZ,
        requested TIMESTAMPTZ, completed TIMESTAMPTZ, report_key TEXT
    )""")
    db.execute('CREATE INDEX IF NOT EXISTS calculator_built ON calculator_visits(built)')


def digest(key, value):
    return hmac.new(os.environ['SESSION_SECRET'].encode(), (key+':'+value).encode(), hashlib.sha256).hexdigest()


def record(request, event, language='', report_id=''):
    mode = request.headers.get('x-calculator-analytics')
    cookie = request.cookies.get('horary_owner','')
    if mode not in ('live','test') or len(cookie)!=64 or not os.getenv('SESSION_SECRET') or not storage.database_url():
        return None
    test = mode=='test' or os.getenv('VERCEL_ENV')!='production'
    token = request.headers.get('x-calculator-chart','')
    if event=='built':
        token = secrets.token_hex(16)
    elif len(token)!=32 or not token.isascii() or not token.isalnum():
        return None
    visitor = digest('calculator',cookie)
    try:
        with storage.connect() as db:
            db.execute("SET LOCAL statement_timeout = '1500ms'")
            if event=='built':
                db.execute("""INSERT INTO calculator_visits(chart_id,visitor,language,is_test)
                              VALUES (%s,%s,%s,%s)""",(token,visitor,language,test))
            else:
                updates = {
                    'png':'png=coalesce(png,now())',
                    'svg':'svg=coalesce(svg,now())',
                    'requested':'requested=coalesce(requested,now())',
                    'completed':'completed=coalesce(completed,now()), report_key=coalesce(report_key,%s)'
                }
                params = [digest('report',report_id)] if event=='completed' else []
                db.execute('UPDATE calculator_visits SET '+updates[event]+
                           ' WHERE chart_id=%s AND visitor=%s AND is_test=%s',
                           params+[token,visitor,test])
        return token
    except (psycopg.Error,RuntimeError):
        # Never retry a reading or prevent a download because statistics failed.
        log.warning('Calculator statistics unavailable for %s',event)
        return None


def summary(db, scope='live', today=None):
    today = today or datetime.now(timezone.utc).date()
    period = [('today',today,today+timedelta(days=1)),
              ('week',today-timedelta(days=7),today),
              ('previous',today-timedelta(days=14),today-timedelta(days=7)),
              ('month',today-timedelta(days=28),today),
              ('all',None,today+timedelta(days=1))]
    params = []
    for name,start,end in period:
        params.extend((name,start,end))
    where = {'live':'NOT (v.is_test OR v.marked_test)','test':'(v.is_test OR v.marked_test)','all':'TRUE'}[scope]
    values = ','.join(['(%s::text,%s::date,%s::date)']*len(period))
    rows = db.execute(f"""
        WITH periods(label,first_day,until_day) AS (VALUES {values}),
        bounds AS (SELECT *,first_day::timestamp AT TIME ZONE 'UTC' AS lo,
                            until_day::timestamp AT TIME ZONE 'UTC' AS hi FROM periods)
        SELECT label,first_day,until_day-1 AS last_day,
          count(v.chart_id) AS charts,
          count(DISTINCT visitor) AS visitors,
          count(DISTINCT visitor) FILTER (WHERE png<hi) AS png,
          count(DISTINCT visitor) FILTER (WHERE svg<hi) AS svg,
          count(DISTINCT visitor) FILTER (WHERE least(png,svg)<hi) AS downloads,
          count(DISTINCT visitor) FILTER (WHERE requested<hi) AS requests,
          count(DISTINCT visitor) FILTER (WHERE least(png,svg)<=requested AND requested<hi) AS after_download,
          count(DISTINCT visitor) FILTER (WHERE completed<hi) AS answers
        FROM bounds LEFT JOIN calculator_visits v ON (lo IS NULL OR built>=lo) AND built<hi AND {where}
        GROUP BY label,first_day,until_day""",params).fetchall()
    return {'started':START,'periods':{r['label']:r for r in rows}}
