"""Owner-only dashboard and private report review."""
import hashlib
import hmac
import os
import secrets
import time
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, Request, Response, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
import storage
import calculator_stats
from ai_costs import saved_report_costs

router = APIRouter()
COOKIE = 'horary_admin'
TTL = 8 * 3600


@router.get('/api/admin/article-analytics')
def article_stats(request: Request, days: Literal['7', '28', '90'] = '28'):
    require_admin(request)
    import article_analytics
    return article_analytics.report(int(days))


def signing_key():
    secret = os.getenv('SESSION_SECRET', '')
    password_hash = os.getenv('HORARY_ADMIN_PASSWORD_HASH', '')
    if not secret or len(password_hash) != 64:
        raise HTTPException(503, 'Admin access is not configured.')
    return (secret + ':admin:' + password_hash).encode()


def session_token():
    payload = f'{int(time.time()) + TTL}.{secrets.token_hex(16)}'
    signature = hmac.new(signing_key(), payload.encode(), hashlib.sha256).hexdigest()
    return payload + '.' + signature


def require_admin(request):
    key = signing_key()
    try:
        expires, nonce, signature = request.cookies.get(COOKIE, '').split('.')
        payload = expires + '.' + nonce
        expected = hmac.new(key, payload.encode(), hashlib.sha256).hexdigest()
        if int(expires) <= time.time() or int(expires) > time.time() + TTL or len(nonce) != 32 or not hmac.compare_digest(signature, expected):
            raise ValueError()
    except (ValueError, TypeError):
        raise HTTPException(401, 'Sign in to view statistics.')


def login_allowed(request):
    ip = request.headers.get('x-vercel-forwarded-for') or (request.client.host if request.client else 'unknown')
    fingerprint = hmac.new(signing_key(), ip.encode(), hashlib.sha256).hexdigest()
    # Five attempts per IP in a rolling 15-minute window, persistent across instances.
    slots = [f'admin:{fingerprint}:{n}' for n in range(5)]
    with storage.connect() as db:
        db.execute('SELECT pg_advisory_xact_lock(8246518)')
        active = {r['key'] for r in db.execute("SELECT key FROM throttle WHERE key=ANY(%s) AND touched > now() - interval '15 minutes'", (slots,)).fetchall()}
        slot = next((s for s in slots if s not in active), None)
        if slot is None:
            raise HTTPException(429, 'Too many sign-in attempts. Wait 15 minutes.')
        db.execute('INSERT INTO throttle(key) VALUES (%s) ON CONFLICT(key) DO UPDATE SET touched=now()', (slot,))


class Login(BaseModel):
    username: str = Field(default='admin', min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


@router.get('/admin')
def admin_page():
    return FileResponse(Path(__file__).parent / 'static' / 'admin.html', headers={'Cache-Control': 'no-store', 'X-Robots-Tag': 'noindex, nofollow'})


@router.post('/api/admin/login')
def login(body: Login, request: Request, response: Response):
    login_allowed(request)
    supplied = hashlib.sha256(body.password.encode()).hexdigest()
    if not hmac.compare_digest(supplied, os.environ['HORARY_ADMIN_PASSWORD_HASH']) or body.username != 'admin':
        raise HTTPException(401, 'Incorrect password.')
    response.set_cookie(COOKIE, session_token(), httponly=True, secure=bool(os.getenv('VERCEL')), samesite='strict', max_age=TTL, path='/')
    return {'ok': True}


@router.post('/api/admin/logout')
def logout(response: Response):
    response.delete_cookie(COOKIE, path='/')
    return {'ok': True}


@router.get('/api/admin/stats')
def stats(request: Request, scope: Literal['all', 'live', 'test'] = 'all'):
    require_admin(request)
    condition = report_filter(scope)
    with storage.connect() as db:
        costs = saved_report_costs(db, condition)
        repeat = db.execute(f"""SELECT count(*) AS returning_archives, coalesce(sum(n-1),0) AS repeat_questions,
            count(*) FILTER (WHERE days>1) AS returned_later
            FROM (SELECT owner,count(*) AS n,count(DISTINCT (created AT TIME ZONE 'UTC')::date) AS days
                  FROM reports WHERE {condition} GROUP BY owner HAVING count(*)>1) visits""").fetchone()
        totals = db.execute(f"""SELECT count(*) AS reports,
            count(*) FILTER (WHERE nullif(trim(data->'answer'->>'summary'),'') IS NOT NULL) AS answers,
            count(*) FILTER (WHERE data->>'journal'='happened') AS happened,
            count(*) FILTER (WHERE data->>'journal'='missed') AS missed,
            count(*) FILTER (WHERE data->>'journal'='pending') AS pending,
            count(DISTINCT owner) AS browser_archives,
            count(*) FILTER (WHERE created >= now() - interval '24 hours') AS last_24h,
            count(*) FILTER (WHERE created >= now() - interval '7 days') AS last_7d,
            count(*) FILTER (WHERE share IS NOT NULL) AS shared,
            count(*) FILTER (WHERE feedback=1) AS helpful,
            count(*) FILTER (WHERE feedback=0) AS not_helpful,
            coalesce(sum((data->'usage'->>'prompt_tokens')::bigint),0) AS input_tokens,
            coalesce(sum((data->'usage'->>'completion_tokens')::bigint),0) AS output_tokens
            FROM reports WHERE {condition}""").fetchone()
        daily = db.execute(f"""SELECT to_char(d.day,'YYYY-MM-DD') AS day, count(r.id) AS reports,
            count(*) FILTER (WHERE nullif(trim(r.data->'answer'->>'summary'),'') IS NOT NULL) AS answers,
            count(DISTINCT r.owner) AS archives
            FROM generate_series((now() AT TIME ZONE 'UTC')::date - 29,
                (now() AT TIME ZONE 'UTC')::date, interval '1 day') d(day)
            LEFT JOIN (SELECT * FROM reports WHERE {condition}) r ON (r.created AT TIME ZONE 'UTC')::date = d.day::date
            GROUP BY d.day ORDER BY d.day""").fetchall()
        languages = db.execute(f"""SELECT coalesce(data->>'language','ru') AS label, count(*) AS count,
            count(*) FILTER (WHERE nullif(trim(data->'answer'->>'summary'),'') IS NOT NULL) AS answers,
            count(DISTINCT owner) AS archives, count(*) FILTER (WHERE feedback=1) AS helpful,
            count(feedback) AS rated
            FROM reports WHERE {condition} GROUP BY 1 ORDER BY 2 DESC,1""").fetchall()
        topics = db.execute(f'SELECT topic AS label,count(*) AS count FROM reports WHERE {condition} GROUP BY 1 ORDER BY 2 DESC').fetchall()
        models = db.execute(f"SELECT coalesce(data->>'model','unknown') AS label,count(*) AS count FROM reports WHERE {condition} GROUP BY 1 ORDER BY 2 DESC").fetchall()
        quota = db.execute("SELECT to_char(now() AT TIME ZONE 'UTC','YYYY-MM') AS month, coalesce((SELECT reservations FROM quota WHERE month=to_char(now() AT TIME ZONE 'UTC','YYYY-MM')),0) AS reservations").fetchone()
        import journey
        insight=journey.summary(db,scope,condition)
        calc = calculator_stats.summary(db,scope)
    return {'scope': scope, 'journey':insight, 'calculator': calc, 'costs': costs, 'totals': {**totals, **repeat}, 'daily': daily, 'languages': languages, 'topics': topics,
            'models': models, 'quota': {**quota, 'limit': 380, 'reserve_per_call': 0.05},
            'generated_at': int(time.time())}


@router.get('/api/admin/questions')
def questions(request: Request, page: int = Query(1, ge=1, le=100000), scope: Literal['all', 'live', 'test'] = 'all'):
    require_admin(request)
    with storage.connect() as db:
        rows = db.execute(f"""SELECT id, created, question, city, topic,
            {TEST_EXPRESSION} AS is_test,
            coalesce(data->>'language','ru') AS language,
            coalesce(data->>'model','unknown') AS model
            FROM reports WHERE {report_filter(scope)} ORDER BY created DESC, id DESC LIMIT 21 OFFSET %s""",
            ((page - 1) * 20,)).fetchall()
    return {'items': rows[:20], 'page': page, 'has_more': len(rows) > 20}


@router.get('/api/admin/questions/{report_id}')
def question_detail(report_id: str, request: Request):
    require_admin(request)
    with storage.connect() as db:
        row = db.execute("""SELECT question, city, created,
            data->'answer' AS answer FROM reports WHERE id=%s""", (report_id,)).fetchone()
    if row is None:
        raise HTTPException(404, 'Report not found.')
    return row


# Owner-only, reversible label. Never infer test status from text or location.
TEST_EXPRESSION = "coalesce(data->'admin_test' = 'true'::jsonb, false)"


def report_filter(scope):
    return {'all': 'TRUE', 'live': f'NOT ({TEST_EXPRESSION})', 'test': TEST_EXPRESSION}[scope]


class TestLabel(BaseModel):
    is_test: bool


@router.post('/api/admin/questions/{report_id}/test')
def label_test(report_id: str, body: TestLabel, request: Request):
    require_admin(request)
    with storage.connect() as db:
        row = db.execute("UPDATE reports SET data=jsonb_set(data, '{admin_test}', to_jsonb(%s::boolean), true) WHERE id=%s RETURNING id", (body.is_test, report_id)).fetchone()
        if row:
            db.execute('UPDATE calculator_visits SET marked_test=%s WHERE report_key=%s',
                       (body.is_test,calculator_stats.digest('report',report_id)))
    if row is None:
        raise HTTPException(404, 'Report not found.')
    return {'ok': True, 'is_test': body.is_test}
