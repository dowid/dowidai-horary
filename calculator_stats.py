"""First-party, opt-in calculator counts. Separate rows for calculator opens and successful builds."""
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


def migrate_sky(db):
    db.execute("""CREATE TABLE IF NOT EXISTS sky_events (
        built TIMESTAMPTZ NOT NULL DEFAULT now(), visitor TEXT NOT NULL, language TEXT NOT NULL,
        tool TEXT NOT NULL, action TEXT NOT NULL, source TEXT, is_test BOOLEAN NOT NULL
    )""")

def migrate(db):
    migrate_sky(db)
    db.execute("""CREATE TABLE IF NOT EXISTS calculator_visits (
        chart_id TEXT PRIMARY KEY, visitor TEXT NOT NULL,
        built TIMESTAMPTZ NOT NULL DEFAULT now(), language TEXT NOT NULL,
        is_test BOOLEAN NOT NULL, marked_test BOOLEAN NOT NULL DEFAULT FALSE, png TIMESTAMPTZ, svg TIMESTAMPTZ,
        requested TIMESTAMPTZ, completed TIMESTAMPTZ, report_key TEXT
    )""")
    db.execute("""ALTER TABLE calculator_visits
        ADD COLUMN IF NOT EXISTS source TEXT,
        ADD COLUMN IF NOT EXISTS article TEXT,
        ADD COLUMN IF NOT EXISTS is_open BOOLEAN NOT NULL DEFAULT FALSE""")
    db.execute('CREATE INDEX IF NOT EXISTS calculator_built ON calculator_visits(built)')


def digest(key, value):
    return hmac.new(os.environ['SESSION_SECRET'].encode(), (key+':'+value).encode(), hashlib.sha256).hexdigest()


AI_SERVICES = ('chatgpt','perplexity','claude','gemini','copilot','grok','deepseek')


def attribution(headers):
    from editorial import ARTICLE_SLUGS, extra_articles
    from i18n import LANGUAGES
    source = headers.get('x-calculator-source')
    if source not in AI_SERVICES + ('google','google_ads','bing','yandex','duckduckgo','pinterest','social','ai','other','direct'):
        return None, None
    path = headers.get('x-calculator-article','')
    parts = path.split('/')
    if len(parts)==4 and parts[0]=='' and parts[1] in LANGUAGES and parts[2]=='articles':
        if parts[3] in ARTICLE_SLUGS or parts[3] in extra_articles(parts[1]):
            return source, path
    return source, ''


def record(request, event, language='', report_id='', *, tool='', action=''):
    mode = request.headers.get('x-calculator-analytics')
    cookie = request.cookies.get('horary_owner','')
    if mode not in ('live','test') or len(cookie)!=64 or not os.getenv('SESSION_SECRET') or not storage.database_url():
        return None
    test = mode=='test' or os.getenv('VERCEL_ENV')!='production'
    token = request.headers.get('x-calculator-chart','')
    if event in ('built','open','sky'):
        token = secrets.token_hex(16)
    elif len(token)!=32 or not token.isascii() or not token.isalnum():
        return None
    visitor = digest('calculator',cookie)
    try:
        with storage.connect() as db:
            db.execute("SET LOCAL statement_timeout = '1500ms'")
            if event=='sky':
                source,_=attribution(request.headers)
                db.execute("""INSERT INTO sky_events(visitor,language,tool,action,source,is_test)
                              VALUES (%s,%s,%s,%s,%s,%s)""",(visitor,language,tool,action,source,test))
            elif event in ('built','open'):
                source, article = attribution(request.headers)
                db.execute("""INSERT INTO calculator_visits(chart_id,visitor,language,is_test,source,article,is_open)
                              VALUES (%s,%s,%s,%s,%s,%s,%s)""",(token,visitor,language,test,source,article,event=='open'))
            else:
                updates = {
                    'png':'png=coalesce(png,now())',
                    'svg':'svg=coalesce(svg,now())',
                    'requested':'requested=coalesce(requested,now())',
                    'completed':'completed=coalesce(completed,now()), report_key=coalesce(report_key,%s)'
                }
                params = [digest('report',report_id)] if event=='completed' else []
                db.execute('UPDATE calculator_visits SET '+updates[event]+
                           ' WHERE NOT is_open AND chart_id=%s AND visitor=%s AND is_test=%s',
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
          grouping(source,article,language) AS mask, source, article, language,
          count(DISTINCT visitor) AS arrivals,
          count(v.chart_id) FILTER (WHERE NOT is_open) AS charts,
          count(DISTINCT visitor) FILTER (WHERE NOT is_open) AS visitors,
          count(DISTINCT visitor) FILTER (WHERE source='google') AS google,
          count(DISTINCT visitor) FILTER (WHERE png<hi) AS png,
          count(DISTINCT visitor) FILTER (WHERE svg<hi) AS svg,
          count(DISTINCT visitor) FILTER (WHERE least(png,svg)<hi) AS downloads,
          count(DISTINCT visitor) FILTER (WHERE requested<hi) AS requests,
          count(DISTINCT visitor) FILTER (WHERE least(png,svg)<=requested AND requested<hi) AS after_download,
          count(DISTINCT visitor) FILTER (WHERE completed<hi) AS answers
        FROM bounds LEFT JOIN calculator_visits v ON (lo IS NULL OR built>=lo) AND built<hi AND {where}
        GROUP BY label,first_day,until_day, GROUPING SETS ((),(source),(article),(language),(source,article,language))
        ORDER BY arrivals DESC, visitors DESC, source, article, language""",params).fetchall()
    dims = {3:'sources',5:'articles',6:'languages',0:'paths'}
    periods = {r['label']:{**r,**{key:[] for key in dims.values()}} for r in rows if r['mask']==7}
    for row in rows:
        if row['mask'] in dims and row['arrivals']:
            periods[row['label']][dims[row['mask']]].append(row)
    if db.execute("SELECT to_regclass('sky_events') AS tbl").fetchone()['tbl']:
        condition={'live':'NOT is_test','test':'is_test','all':'TRUE'}[scope]
        sky=db.execute(f"""
            WITH periods(label,first_day,until_day) AS (VALUES {values})
            SELECT label,tool,language,
                count(DISTINCT visitor) FILTER (WHERE action='open') AS opens,
                count(DISTINCT visitor) FILTER (WHERE action='open' AND source='google') AS google,
                count(DISTINCT visitor) FILTER (WHERE action='calculated') AS calculated,
                count(DISTINCT visitor) FILTER (WHERE action='calculator') AS clicks
            FROM periods JOIN sky_events ON
                (first_day IS NULL OR built>=first_day::timestamp AT TIME ZONE 'UTC')
                AND built<until_day::timestamp AT TIME ZONE 'UTC' AND {condition}
            GROUP BY label,tool,language ORDER BY opens DESC,tool,language""",params).fetchall()
        for item in sky:
            periods[item['label']].setdefault('sky',[]).append(item)
    return {'started':START,'periods':periods}
