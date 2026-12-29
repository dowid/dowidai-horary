from datetime import date
from fastapi.testclient import TestClient
import app, guides, i18n, seo, sky, sky_ui
from editorial import RELATIONS, SKY

def test_localized_discovery():
    with TestClient(app.app) as client:
        for lang in i18n.LANGUAGES:
            assert len(sky_ui.EXTRA[lang])==11
            assert len(guides.REL_COPY[lang])==len(RELATIONS)==11
            home=client.get('/'+lang).text
            for i,slug in enumerate(RELATIONS):
                assert '/'+slug in seo.PATHS and f'/{lang}/{slug}' in home
                page=client.get('/'+lang+'/'+slug).text
                title,description,sample=guides.REL_COPY[lang][i]
                assert title in page and description in page
                assert sample in page and 10<=len(sample)<=500
                assert page.count('id="questionForm"')==1 and page.split('<section id="result"')[0].count('<h1>')==1
                assert 'class="guide-pick"' in page
            assert client.get('/'+lang+'/'+SKY[3]).text.count('data-phase=')==49

def test_preview_sample(monkeypatch):
    with TestClient(app.app) as client:
        monkeypatch.setenv('VERCEL_ENV','production')
        assert client.get('/preview-engagement').status_code==404
        monkeypatch.setenv('VERCEL_ENV','preview')
        html=client.get('/preview-engagement').text
        assert 'sampleJourney' in html and 'adminLogin' not in html
        assert client.get('/api/admin/stats').status_code==401

def test_moon_calendar_and_station():
    events=sky.phases(2027)
    assert len(events)==49
    assert events[0][0].strftime('%m-%d %H:%M')=='01-07 20:24'
    assert events[2][0].strftime('%m-%d %H:%M')=='01-22 12:17'
    for dt,k in events:
        jd=sky.julian(dt)
        assert abs(sky.delta(sky.position(jd,1)[0]-sky.position(jd,0)[0],90*k))<.001
    turns=sky.mercury_turns(date(2027,2,9))
    assert sky.utc(turns[0]).strftime('%m-%d %H:%M')=='02-09 17:36'
    assert sky.utc(turns[1]).strftime('%m-%d %H:%M')=='03-03 12:32'
