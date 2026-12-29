from unittest.mock import MagicMock
import pytest
from fastapi.testclient import TestClient
import app
import i18n
import observatory as obs
import storage


@pytest.mark.parametrize('lang',i18n.LANGUAGES)
def test_tools(lang,monkeypatch):
    monkeypatch.setenv('VERCEL_ENV','preview')
    def forbidden(*a,**kw):
        pytest.fail('Unexpected storage or AI request')
    for module,name in ((storage,'reserve'),(storage,'connect'),(app,'detect_topic')):
        monkeypatch.setattr(module,name,forbidden)
    with TestClient(app.app) as client:
        home=client.get('/'+lang).text
        assert 'id="freeTools"' in home and 'id="safeCard"' in home
        assert home.count('class="extra-pick"')==4
        assert client.get('/manifest/'+lang+'.webmanifest').json()['start_url']=='/'+lang
        sample=dict(first=dict(language=lang,city_id='2950159',moment='1990-05-10T15:30'),
                    second=dict(language=lang,city_id='1850147',moment='1992-08-14T09:15'),
                    day='2026-12-28')
        for tool in obs.OBSERVATORY:
            path='/'+lang+'/'+tool
            assert f'href="{path}"' in home
            page=client.get(path)
            assert 'noindex' in page.headers['x-robots-tag']
            assert page.text.count('id="astroForm"')==1 and '/static/tools.js' in page.text
            data=client.post('/api/tools/'+tool,json=sample).json()
            assert data['title'] and data['rows']
            if tool==obs.HOURS:
                assert len(data['rows'])==26
                assert data['rows'][2][0].endswith(i18n.technical_text('Луна',lang))
            if tool==obs.NATAL:
                assert 'ХОРАР · КАРТА МОМЕНТА' not in data['svg']
                assert len(data['rows'])==7


def test_local_time_validation():
    with TestClient(app.app) as client:
        body=dict(first=dict(language='de',city_id='2950159',moment='2026-03-29T02:30'))
        assert client.post('/api/tools/'+obs.ASC,json=body).json()['detail']=='dst'
        body['first']['clock']='utc'
        assert client.post('/api/tools/'+obs.ASC,json=body).status_code==200
        assert client.post('/api/tools/'+obs.PAIR,json=body).status_code==422
        assert client.post('/api/tools/'+obs.HOURS,json=body).status_code==422


def test_failed_ai_format_allows_retry(monkeypatch):
    monkeypatch.setattr(app,'status',lambda:dict(paused=False,ready=True))
    monkeypatch.setenv('SESSION_SECRET','test')
    monkeypatch.setenv('OPENAI_API_KEY','test')
    monkeypatch.delenv('VERCEL',raising=False)
    ticket=dict(slot='daily',ip_key='ip',touched=123)
    monkeypatch.setattr(storage,'reserve',lambda *a,**kw:ticket)
    release=MagicMock()
    monkeypatch.setattr(storage,'release_clarification',release)
    monkeypatch.setattr(app,'detect_topic',lambda *a:({'status':'ok','topic':'career'},{}))
    mock=MagicMock()
    mock.return_value.__enter__.return_value.post.return_value.json.return_value={'choices':[]}
    monkeypatch.setattr(app.httpx,'Client',mock)
    with TestClient(app.app) as client:
        client.get('/en')
        response=client.post('/api/readings',json=dict(city_id='2950159',language='en',
                             question='Will I get this job?',consent=True))
        assert response.status_code==503 and response.headers['x-reading-failure']=='format'
        release.assert_called_once_with(ticket,issue_token=False)


def test_failure_releases_only_reserved_attempt(monkeypatch):
    conn=MagicMock()
    monkeypatch.setattr(storage,'connect',lambda:conn)
    db=conn.__enter__.return_value
    storage.release_clarification(dict(slot='daily',ip_key='rate',touched=123),issue_token=False)
    calls=db.execute.call_args_list
    assert len(calls)==3
    for call,key in zip(calls[1:],('daily','rate')):
        assert 'DELETE FROM throttle' in call.args[0]
        assert call.args[1]==(key,123)
