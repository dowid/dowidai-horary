import hashlib
import pytest
from fastapi.testclient import TestClient
import app as web
import admin
import article_analytics as analytics
import i18n
from editorial import ARTICLE_SLUGS


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    analytics._cache.clear()
    monkeypatch.delenv('GA4_SERVICE_ACCOUNT_JSON', raising=False)
    monkeypatch.delenv('VERCEL_ENV', raising=False)
    monkeypatch.setenv('SESSION_SECRET', 'unit-tests-only')
    monkeypatch.setenv('HORARY_ADMIN_PASSWORD_HASH', hashlib.sha256(b'unit').hexdigest())


def sample():
    path = '/en/articles/how-to-read-horary-chart'
    def row(event, users, count):
        return {'dimensionValues': [{'value': path}, {'value': event}],
                'metricValues': [{'value': str(users)}, {'value': str(count)}]}
    return {'dimensionHeaders': [{'name': 'customEvent:article_path'}, {'name': 'eventName'}],
            'metricHeaders': [{'name': 'totalUsers'}, {'name': 'eventCount'}],
            'metadata': {'timeZone': 'UTC'}, 'rowCount': 3,
            'rows': [row('article_viewed', 4, 9), row('reading_submitted', 2, 3), row('reading_completed', 2, 2)]}


def test_endpoint_requires_admin_and_validates_period(monkeypatch):
    calls = []
    monkeypatch.setattr(analytics, 'report', lambda days: calls.append(days) or {'available': False, 'reason': 'not_configured'})
    with TestClient(web.app) as c:
        assert c.get('/api/admin/article-analytics').status_code == 401
        assert calls == []
        c.cookies.set(admin.COOKIE, admin.session_token())
        for days in (7, 28, 90):
            r = c.get('/api/admin/article-analytics', params={'days': days})
            assert r.status_code == 200
            assert r.headers['cache-control'] == 'no-store'
        assert calls == [7, 28, 90]
        assert c.get('/api/admin/article-analytics?days=8').status_code == 422


def test_report_does_not_confuse_users_with_views_or_event_counts():
    result = analytics.summarize(sample(), 7)
    row = next(r for r in result['items'] if r['path'] == '/en/articles/how-to-read-horary-chart')
    assert (row['visitors'], row['questions'], row['answers']) == (4, 3, 2)
    assert len(result['items']) == len(ARTICLE_SLUGS)*len(i18n.LANGUAGES)
    assert all(r['path'].split('/')[1] in i18n.LANGUAGES for r in result['items'])
    assert result['tracking_started'] == '2026-12-08'
    assert 'total_visitors' not in result  # Never sum users across articles.


def test_request_excludes_tests_and_unregistered_article_paths():
    body = analytics.request_body(28)
    filters = body['dimensionFilter']['andGroup']['expressions']
    assert filters[0]['filter']['stringFilter']['value'] == 'live'
    assert set(filters[1]['filter']['inListFilter']['values']) == {'article_viewed', 'reading_submitted', 'reading_completed'}
    assert body['dateRanges'] == [{'startDate': '28daysAgo', 'endDate': 'yesterday'}]
    assert len(filters[2]['filter']['inListFilter']['values']) == len(ARTICLE_SLUGS)*len(i18n.LANGUAGES)


def test_missing_access_is_not_zero_and_preview_cannot_read_production(monkeypatch):
    monkeypatch.setattr(analytics, 'fetch_report', lambda days: pytest.fail('Must not query Google'))
    assert analytics.report(7) == {'available': False, 'reason': 'not_configured'}
    monkeypatch.setenv('GA4_SERVICE_ACCOUNT_JSON', 'test-config')
    monkeypatch.setenv('VERCEL_ENV', 'preview')
    assert analytics.report(7) == {'available': False, 'reason': 'preview_disabled'}


def test_cache_errors_and_data_quality(monkeypatch):
    monkeypatch.setenv('GA4_SERVICE_ACCOUNT_JSON', 'test-config')
    calls = []
    monkeypatch.setattr(analytics, 'fetch_report', lambda days: calls.append(days) or sample())
    first = analytics.report(28)
    first['items'].clear()
    assert len(analytics.report(28)['items']) == len(ARTICLE_SLUGS)*len(i18n.LANGUAGES)
    assert calls == [28]
    raw = sample()
    raw['metadata'].update(subjectToThresholding=True, dataLossFromOtherRow=True, samplingMetadatas=[{}])
    assert set(analytics.summarize(raw, 7)['warnings']) == {'thresholding', 'data_loss', 'sampling'}
    raw['rowCount'] = 1001
    with pytest.raises(analytics.ReportUnavailable):
        analytics.summarize(raw, 7)
    def failed(days):
        raise analytics.ReportUnavailable('access_denied')
    monkeypatch.setattr(analytics, 'fetch_report', failed)
    assert analytics.report(90) == {'available': False, 'reason': 'access_denied'}
