"""Owner-only aggregate GA4 report. No browser credentials or user-level data."""
import json
import os
import time
from copy import deepcopy
from datetime import datetime, timedelta
from functools import partial
from pathlib import Path
from threading import Lock
from zoneinfo import ZoneInfo

import httpx
from editorial import ARTICLE_SLUGS

PROPERTY = '560879396'
STARTED = '2026-12-08'
TTL = 600
_cache = {}
_lock = Lock()


class ReportUnavailable(Exception):
    def __init__(self, code):
        self.code = code


def catalog():
    import i18n
    root = Path(__file__).parent
    titles = {}
    for name in ('search_articles.json', 'december_articles.json'):
        for item in json.loads((root / 'content' / name).read_text(encoding='utf-8')):
            for lang in ('ru', 'en'):
                titles[f'/{lang}/articles/{item["slug"]}'] = item[lang]['title']
    legacy = {
        'what-is-horary': ('Что такое хорарная астрология', 'What is horary astrology?'),
        'history': ('История хорарной астрологии', 'History of horary astrology'),
        'methods': ('Как читают хорарную карту', 'How a horary chart is read'),
        'evidence': ('Астрология и научные данные', 'Astrology and evidence'),
    }
    for slug, names in legacy.items():
        for lang, title in zip(('ru', 'en'), names):
            titles[f'/{lang}/articles/{slug}'] = title
    from guides import copy_for, LESSONS, FEATURES, growth, LONDON, LONDON_COPY
    for lang in i18n.LANGUAGES:
        from guides import field_copy
        for slug,row in field_copy(lang).items():
            titles[f'/{lang}/articles/{slug}'] = row[0]
        copy = copy_for(lang)
        titles[f'/{lang}/articles/{LONDON}'] = LONDON_COPY[lang][0]
        for slug in FEATURES:
            titles[f'/{lang}/articles/{slug}'] = growth(lang)['articles'][slug][0]
        for i, slug in enumerate(LESSONS):
            titles[f'/{lang}/articles/{slug}'] = copy['articles'][i][0]
        titles[f'/{lang}/articles/methods'] = copy['method']
        titles[f'/{lang}/articles/how-to-read-horary-chart'] = copy['read']
        for slug in ARTICLE_SLUGS:
            if f'/{lang}/articles/{slug}' in titles:
                continue
            import re
            from html import unescape
            source = (root/'static/en/articles'/f'{slug}.html').read_text(encoding='utf-8')
            title = unescape(re.search(r'<title>(.*?)</title>', source, re.S)[1])
            titles[f'/{lang}/articles/{slug}'] = i18n.translate(title,lang)
    return [{'path': f'/{lang}/articles/{slug}', 'title': titles.get(f'/{lang}/articles/{slug}', slug), 'language': lang}
            for slug in ARTICLE_SLUGS for lang in i18n.LANGUAGES]


def request_body(days):
    return {
        'dateRanges': [{'startDate': f'{days}daysAgo', 'endDate': 'yesterday'}],
        'dimensions': [{'name': 'customEvent:article_path'}, {'name': 'eventName'}],
        'metrics': [{'name': 'totalUsers'}, {'name': 'eventCount'}],
        'dimensionFilter': {'andGroup': {'expressions': [
            {'filter': {'fieldName': 'customEvent:traffic_mode', 'stringFilter': {'matchType': 'EXACT', 'value': 'live', 'caseSensitive': True}}},
            {'filter': {'fieldName': 'eventName', 'inListFilter': {'values': ['article_viewed', 'reading_submitted', 'reading_completed'], 'caseSensitive': True}}},
            {'filter': {'fieldName': 'customEvent:article_path', 'inListFilter': {'values': [a['path'] for a in catalog()], 'caseSensitive': True}}},
        ]}},
        'limit': 1000,
        'returnPropertyQuota': True,
    }


def fetch_report(days):
    # Fixed Google endpoints and readonly scope. Never return raw upstream errors.
    try:
        from google.oauth2.service_account import Credentials
        from google.auth.transport.requests import Request
        info = json.loads(os.environ['GA4_SERVICE_ACCOUNT_JSON'])
        if info.get('type') != 'service_account' or info.get('token_uri') != 'https://oauth2.googleapis.com/token':
            raise ValueError('Unsupported credential type')
        credentials = Credentials.from_service_account_info(info, scopes=['https://www.googleapis.com/auth/analytics.readonly'])
        credentials.refresh(partial(Request(), timeout=8))
        response = httpx.post(f'https://analyticsdata.googleapis.com/v1beta/properties/{PROPERTY}:runReport',
                              headers={'Authorization': 'Bearer ' + credentials.token}, json=request_body(days), timeout=20)
    except Exception:
        raise ReportUnavailable('connection_failed') from None
    if response.status_code in (401, 403):
        raise ReportUnavailable('access_denied')
    if response.status_code == 429:
        raise ReportUnavailable('quota_exceeded')
    if response.status_code != 200:
        raise ReportUnavailable('report_unavailable')
    try:
        return response.json()
    except ValueError:
        raise ReportUnavailable('report_unavailable') from None


def summarize(raw, days):
    expected_dimensions = ['customEvent:article_path', 'eventName']
    if [d['name'] for d in raw.get('dimensionHeaders', [])] != expected_dimensions or [m['name'] for m in raw.get('metricHeaders', [])] != ['totalUsers', 'eventCount']:
        raise ReportUnavailable('report_unavailable')
    rows = raw.get('rows', [])
    if raw.get('rowCount', len(rows)) > len(rows):
        raise ReportUnavailable('incomplete_report')
    metadata = raw.get('metadata', {})
    timezone = metadata.get('timeZone', 'UTC')
    try:
        today = datetime.now(ZoneInfo(timezone)).date()
    except (KeyError, ValueError):
        raise ReportUnavailable('report_unavailable') from None
    result = {a['path']: dict(a, visitors=0, questions=0, answers=0) for a in catalog()}
    for row in rows:
        path, event = [d['value'] for d in row['dimensionValues']]
        if path not in result:
            continue
        users, count = [max(0, int(m['value'])) for m in row['metricValues']]
        if event == 'article_viewed':
            result[path]['visitors'] = users
        elif event == 'reading_submitted':
            result[path]['questions'] = count
        elif event == 'reading_completed':
            result[path]['answers'] = count
    warnings = []
    if metadata.get('subjectToThresholding'):
        warnings.append('thresholding')
    if metadata.get('samplingMetadatas'):
        warnings.append('sampling')
    if metadata.get('dataLossFromOtherRow'):
        warnings.append('data_loss')
    end = today - timedelta(days=1)
    return {'available': True, 'source': 'Google Analytics 4', 'property': PROPERTY, 'days': days,
            'date_from': str(today - timedelta(days=days)), 'date_to': str(end), 'timezone': timezone,
            'tracking_started': STARTED, 'before_tracking': str(end) < STARTED,
            'items': sorted(result.values(), key=lambda a: (-a['questions'], -a['visitors'], a['path'])),
            'warnings': warnings, 'generated_at': int(time.time())}


def report(days):
    # Do not let preview read production analytics, even if credentials were copied.
    if os.getenv('VERCEL_ENV') == 'preview':
        return {'available': False, 'reason': 'preview_disabled'}
    if not os.getenv('GA4_SERVICE_ACCOUNT_JSON'):
        return {'available': False, 'reason': 'not_configured'}
    with _lock:
        cached = _cache.get(days)
        if cached and time.monotonic() - cached[0] < TTL:
            return deepcopy(cached[1])
        try:
            value = summarize(fetch_report(days), days)
        except ReportUnavailable as error:
            return {'available': False, 'reason': error.code}
        except (KeyError, ValueError, TypeError):
            return {'available': False, 'reason': 'report_unavailable'}
        _cache[days] = (time.monotonic(), value)
        return deepcopy(value)
