from fastapi.testclient import TestClient
import pytest
import app
import i18n
from calculator_ui import COPY


def test_free_calculator_needs_no_session_db_ai_or_quota(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail('calculator touched AI, archive or quota')
    monkeypatch.setenv('AI_PAUSED','1')
    monkeypatch.delenv('OPENAI_API_KEY',raising=False)
    monkeypatch.delenv('SESSION_SECRET',raising=False)
    monkeypatch.setattr(app.storage,'reserve',forbidden)
    monkeypatch.setattr(app.storage,'connect',forbidden)
    monkeypatch.setattr(app,'detect_topic',forbidden)
    with TestClient(app.app) as client:
        payload = dict(city_id='1850147',moment='2026-12-21T01:00')
        for lang in i18n.LANGUAGES:
            url = f'/{lang}/horary-calculator'
            assert f'href="{url}"' in client.get('/'+lang).text
            page = client.get(url).text
            assert COPY[lang]['title'] in page and page.count('id="city"')==1
            form = page.split('<form id="chartForm">')[1].split('</form>')[0]
            assert 'id="question"' not in form and 'id="consent"' not in form
            client.cookies.clear()
            response = client.post('/api/chart', json=dict(payload,language=lang))
            assert response.status_code == 200
            result = response.json()
            assert result['data']['time']=='2026-12-20T16:00:00+00:00'
            assert len(result['data']['houses'])==12 and len(result['data']['planets'])==7
            assert 'answer' not in result['data'] and result['export_svg'].startswith('<svg')
        assert client.post('/api/chart',json={'language':'ru','city_id':'1850147'}).status_code==200


def test_calculator_validates_ambiguous_times_and_city():
    with TestClient(app.app) as client:
        payload = dict(language='en',city_id='5128581')
        for moment in ['2026-11-01T01:30','2026-03-08T02:30']:
            response = client.post('/api/chart',json=dict(payload,moment=moment))
            assert response.status_code==422 and response.json()['detail']=='dst'
        for overrides in [dict(city_id='missing'),dict(moment='1890-01-01T01:00'),dict(language='zz'),dict(question='private')]:
            assert client.post('/api/chart',json=payload|overrides).status_code == 422
        response = client.post('/api/chart',json=dict(payload,moment='2026-11-01T01:30',clock='utc'))
        assert response.json()['data']['time']=='2026-11-01T01:30:00+00:00'
