from datetime import date,datetime,timezone
import re
from fastapi.testclient import TestClient
import app, sky, sky_ui, i18n
from editorial import SKY

def test_lunar_windows():
    for day in (date(2026,12,22),date(2027,3,20),date(2028,2,29)):
        periods,hits=sky.lunar_day(day)
        assert len(periods)==5
        for a,b,d,s in periods:
            assert a<=b<d and 1.8<d-a<3
            assert int(sky.position(d-.0001,1)[0]//30)==s
            assert int(sky.position(d+.0001,1)[0]//30)==(s+1)%12
            assert not any(b<t<d for t,_,_ in hits)
        for t,p,angle in hits:
            assert abs(abs(sky.delta(sky.position(t,1)[0],sky.position(t,p)[0]))-angle)<.0001

def test_calendar():
    assert [list(x) for x in sky.retrogrades(2027)]==sky_ui.CYCLES
    assert [sky.utc(a).strftime('%m-%d') for a,b,p in sky_ui.CYCLES if p==2]==['02-09','06-10','10-07']
    for a,b,p in sky_ui.CYCLES:
        assert sky.position(a-.01,p)[3]>0>sky.position(a+.01,p)[3]
        assert sky.position(b-.01,p)[3]<0<sky.position(b+.01,p)[3]

def test_pages():
    with TestClient(app.app) as c:
        sitemap=c.get('/sitemap.xml').text
        for lang in i18n.LANGUAGES:
            assert len(sky_ui.LABELS[lang])==20
            home=c.get('/'+lang).text
            assert 'id="hourForm"' in home
            for slug in SKY:
                path='/'+lang+'/'+slug
                assert path in home and path+'</loc>' in sitemap
                page=c.get(path).text
                assert 'id="skyData"' in page and page.count('<h1>')==1
                assert '/'+lang+'/horary-calculator' in page and 'id="questionForm"' not in page
                assert len(re.findall('rel="alternate"',page))==len(i18n.LANGUAGES)+1
        assert c.get('/api/sky/moon/fr/2028-02-29').status_code==200
        assert c.get('/api/sky/moon/en/2027-02-29').status_code==422
        assert c.get('/api/sky/hour/en/5128581').json()['zone']=='America/New_York'
        assert c.get('/api/sky/hour/en/unknown').status_code==404

def test_hour_before_and_after_sunrise():
    for hour in (2,8,13,20):
        t=datetime(2027,1,4,hour,tzinfo=timezone.utc)
        p,a,b=sky.planetary_hour(t,dict(latitude=40.71,longitude=-74,timezone='America/New_York'))
        assert a<=t<b and 0<=p<=6
        if hour==13:assert p==1
