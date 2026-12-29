import re
from html import escape
from fastapi.testclient import TestClient
import app, daily, guides, i18n
from editorial import REVISED, FEATURES, PLANETS, RELATIONS


def test_wheel_and_content_languages():
    with TestClient(app.app) as client:
        baseline = None
        for lang in i18n.LANGUAGES:
            data = guides.growth(lang)
            assert len(data['cases']) == len(RELATIONS)
            assert len(data['planets']) == len(PLANETS)
            assert len(data['ui']) == len(guides.growth('en')['ui'])
            for slug in REVISED + FEATURES:
                page = client.get(f'/{lang}/articles/{slug}').text
                assert escape(data['articles'][slug][2]) in page, (lang,slug)
            res = client.get(f'/api/sky/wheel/{lang}/mars-sign-today?instant=2027-02-15T10:00:00Z')
            assert res.status_code == 200
            assert res.text.count('href="#body-') == 10
            assert res.text.count('class="orbit-row') == 7
            values = re.findall(r'[+-]\d+\.\d{4}°',res.text)
            assert len(values) == 18  # selected planet, seven dates and ten bodies
            baseline = baseline or values
            assert values == baseline


def test_dates_and_wheel_overlap():
    labels = sorted(a%360 for a in daily.spaced([359,0,0,1,1,2,2,3,3,4]).values())
    assert min((a-labels[i-1])%360 for i,a in enumerate(labels)) >= 15.99
    with TestClient(app.app) as client:
        url = '/api/sky/wheel/en/moon-phase-today'
        for instant in ['today','2027-02-29T01:00:00Z','2026-10-01T12:00','2300-01-01T00:00Z']:
            assert client.get(url,params={'instant':instant}).status_code == 422
        def panel(instant):
            return client.get(url,params={'instant':instant}).text
        assert panel('2027-01-07T15:24:00-05:00') == panel('2027-01-07T20:24:00Z')
        assert 'New moon' in panel('2027-01-07T20:24:00Z')
        assert 'Full moon' in panel('2027-01-22T12:00:00Z')
