"""Run with HORARY_DB_TESTS=1 and DATABASE_URL. Uses an isolated temporary schema."""
import os
import secrets
from concurrent.futures import ThreadPoolExecutor
import pytest
import psycopg
from psycopg.rows import dict_row
import storage

pytestmark=pytest.mark.skipif(os.getenv('HORARY_DB_TESTS')!='1',reason='Requires dedicated database integration-test opt-in')


def test_clarification_releases_daily_slot_and_cooldown_but_keeps_budget(db_schema):
    for _ in range(12):
        ticket=storage.reserve('clarifying','same-ip','q',receipt=True)
        assert isinstance(ticket,dict)
        storage.release_clarification(ticket)
    # Immediate continuation is permitted, despite already making >10 clarifications.
    ticket=storage.reserve('clarifying','same-ip','completed',receipt=True)
    assert isinstance(ticket,dict)
    assert storage.reserve('clarifying','same-ip','again',receipt=True)=='rate'
    with db_schema() as db:
        assert db.execute('SELECT reservations FROM quota').fetchone()['reservations']==13
        assert db.execute("SELECT count(*) AS n FROM throttle WHERE key LIKE 'o:clarifying%'").fetchone()['n']==1


def test_old_clarification_cannot_release_new_request(db_schema):
    old=storage.reserve('owner','ip','old',receipt=True)
    storage.release_clarification(old)
    new=storage.reserve('owner','ip','new',receipt=True)
    storage.release_clarification(old)
    assert storage.reserve('owner','ip','blocked',receipt=True)=='rate'
    with db_schema() as db:
        assert db.execute('SELECT touched FROM throttle WHERE key=%s',(new['slot'],)).fetchone()['touched']==new['touched']


def test_clarification_abuse_ceiling(db_schema):
    for _ in range(40):
        ticket=storage.reserve('owner','ip','q',receipt=True)
        assert isinstance(ticket,dict)
        storage.release_clarification(ticket)
    assert storage.reserve('owner','ip','q',receipt=True)=='requests'


def test_continuation_is_owner_bound_single_use_and_bypasses_shared_ip(db_schema):
    ticket=storage.reserve('owner','ip','q',receipt=True)
    token=storage.release_clarification(ticket)
    assert isinstance(token,str)
    assert storage.reserve('other','ip','q') is None
    assert storage.reserve('other','ip','q',receipt=True,continuation=token)=='rate'
    followup=storage.reserve('owner','ip','q',receipt=True,continuation=token)
    assert isinstance(followup,dict)
    assert storage.reserve('owner','ip','q',receipt=True,continuation=token)=='rate'


def test_admin_aggregates_and_persistent_login_throttle(db_schema,monkeypatch):
    import hashlib
    import app as web
    from fastapi.testclient import TestClient
    from psycopg.types.json import Jsonb
    monkeypatch.setenv('SESSION_SECRET','integration-test-secret')
    monkeypatch.setenv('HORARY_ADMIN_PASSWORD_HASH',hashlib.sha256(b'admin-test').hexdigest())
    monkeypatch.delenv('VERCEL',raising=False)
    with db_schema() as db:
        db.execute("INSERT INTO reports(id,owner,question,topic,city,data,feedback) VALUES (%s,%s,%s,%s,%s,%s,1)",('english','private-owner-marker','private-question-marker','career','private-city-marker',Jsonb({'language':'en','model':'test-model','usage':{'prompt_tokens':100,'completion_tokens':20}})))
        db.execute("INSERT INTO reports(id,owner,question,topic,city,data) VALUES (%s,%s,%s,%s,%s,%s)",('legacy','another-owner','another question','relationships','some city',Jsonb({})))
    with TestClient(web.app) as c:
        assert c.get('/api/admin/stats').status_code==401
        assert c.post('/api/admin/login',json={'password':'admin-test'}).status_code==200
        response=c.get('/api/admin/stats')
        assert response.status_code==200
        result=response.json()
        assert result['totals']['reports']==2 and result['totals']['browser_archives']==2
        assert result['totals']['input_tokens']==100 and result['totals']['helpful']==1
        assert len(result['daily'])==30 and sum(d['reports'] for d in result['daily'])==2
        assert {r['label'] for r in result['languages']}=={'ru','en'}
        assert result['quota']['reservations']==0
        assert result['costs']['included_reports']==0
        assert result['costs']['excluded_reports']==2
        assert 'private-' not in response.text
        listing=c.get('/api/admin/questions')
        assert listing.status_code==200 and len(listing.json()['items'])==2
        assert 'private-question-marker' in listing.text
        assert 'private-owner-marker' not in listing.text
        detail=c.get('/api/admin/questions/english')
        assert detail.status_code==200 and detail.json()['city']=='private-city-marker'
        assert detail.headers['cache-control']=='no-store'
        assert c.post('/api/admin/questions/english/test',json={'is_test':True}).status_code==200
        for scope,expected_id in [('test','english'),('live','legacy')]:
            filtered=c.get('/api/admin/stats?scope='+scope).json()
            assert filtered['totals']['reports']==1
            assert sum(d['reports'] for d in filtered['daily'])==1
            assert filtered['costs']['excluded_reports']==1
            assert [r['id'] for r in c.get('/api/admin/questions?scope='+scope).json()['items']]==[expected_id]
        assert c.post('/api/admin/questions/english/test',json={'is_test':False}).status_code==200
        assert c.get('/api/admin/stats?scope=live').json()['totals']['reports']==2
        for _ in range(4):assert c.post('/api/admin/login',json={'password':'bad'}).status_code==401
        assert c.post('/api/admin/login',json={'password':'admin-test'}).status_code==429


def test_cost_query_cached_and_legacy_rows(db_schema):
    from psycopg.types.json import Jsonb
    from ai_costs import saved_report_costs
    with db_schema() as db:
        for rid, data in [('cost', {'model':'gpt-4.1-mini-2025-04-14','usage':{'prompt_tokens':1000,'completion_tokens':100,'prompt_tokens_details':{'cached_tokens':200}}}),('missing',{})]:
            db.execute('INSERT INTO reports(id,owner,question,topic,city,data) VALUES (%s,%s,%s,%s,%s,%s)',(rid,'test','test','career','City',Jsonb(data)))
        costs=saved_report_costs(db)
        assert costs['estimated_total_usd']==pytest.approx(.0005)
        assert costs['estimated_month_usd']==pytest.approx(.0005)
        assert costs['included_reports']==1 and costs['excluded_reports']==1


def test_english_reading_saved_shared_and_keeps_original_language(db_schema,monkeypatch):
    import json
    import app as web
    from fastapi.testclient import TestClient
    monkeypatch.setenv('AI_PAUSED','0')
    monkeypatch.setenv('OPENAI_API_KEY','test-only')
    monkeypatch.setenv('SESSION_SECRET','test-only')
    monkeypatch.delenv('VERCEL',raising=False)
    monkeypatch.setenv('HORARY_AI_MODEL',web.MODEL)
    monkeypatch.setattr(web,'detect_topic',lambda *args: ({'status':'ok','topic':'career'},{}))
    calls=[]
    class Client:
        def __init__(self,**kw):pass
        def __enter__(self):return self
        def __exit__(self,*a):pass
        def post(self,*a,**kw):
            calls.append(kw['json'])
            class Reply:
                def raise_for_status(self):pass
                def json(self):return {'choices':[{'finish_reason':'stop','message':{'content':json.dumps({'status':'ok','summary':'English test summary','factors':[{'text':'Symbolic factor','fact_id':'p0','rule_id':'H005'}],'reflection':'What facts do you know?'})}}], 'usage':{'prompt_tokens':25,'completion_tokens':15}}
            return Reply()
    monkeypatch.setattr(web.httpx,'Client',Client)
    with TestClient(web.app) as c:
        c.get('/en')
        import calculator_stats
        chart_input={'language':'en','city_id':'5128581','moment':'2026-10-23T08:00'}
        assert 'chart_id' not in c.post('/api/chart',json=chart_input).json()
        c.headers['X-Calculator-Analytics']='test'
        c.headers['X-Calculator-Source']='google'
        c.headers['X-Calculator-Article']='/en/articles/methods'
        assert c.post('/api/chart/open/en').status_code==200
        for step in ('open','open','calculator'):
            assert c.post('/api/sky/events/en/planetary-positions/'+step).status_code==200
        with db_schema() as db:
            p=calculator_stats.summary(db,'test')['periods']['all']
            assert p['arrivals']==1 and p['charts']==0
            r=p['sky'][0]
            assert (r['opens'],r['google'],r['clicks'])==(1,1,1)
        built=c.post('/api/chart',json=chart_input).json()
        original=built['data']
        c.headers['X-Calculator-Chart']=built['chart_id']
        with TestClient(web.app) as stranger:
            stranger.get('/en')
            stranger.post('/api/chart/download/png',headers=dict(c.headers))
        with db_schema() as db:
            assert calculator_stats.summary(db,'test')['periods']['all']['downloads']==0
        for fmt in ('png','png','svg'):
            assert c.post('/api/chart/download/'+fmt).status_code==200
        assert not calls
        r=c.post('/api/readings',json={'chart_time':original['time'],'question':'How can I reflect on my current job?','city_id':'5128581','topic':'career','consent':True,'language':'en'},headers={'X-Horary-Language':'en'})
        assert r.status_code==200
        data=r.json();rid=data['id']
        with db_schema() as db:
            totals=calculator_stats.summary(db,'test')['periods']['all']
            assert totals['paths'][0]['article']=='/en/articles/methods'
            assert totals['paths'][0]['google']==1
            for key in ('charts','visitors','downloads','png','svg','requests','after_download','answers'):
                assert totals[key]==1, key
        assert data['data']['language']=='en'
        for key in ('time','latitude','longitude','houses','planets','aspects'):
            assert data['data'][key]==original[key]
        assert 'на английском' in calls[0]['messages'][0]['content']
        url='/api/readings/'+rid
        assert c.post(url+'/journal',json={'outcome':'bad'}).status_code==422
        for choice in ('pending','missed',None,'happened'):
            assert c.post(url+'/journal',json={'outcome':choice}).json()=={'outcome':choice}
            assert c.get('/api/archive').json()[0]['outcome']==choice
        assert c.post(url+'/feedback',json={'value':1}).status_code==200
        private=c.get(url).json()
        assert private['feedback']==1 and private['outcome']=='happened'
        with TestClient(web.app) as other:
            other.get('/en')
            assert other.post(url+'/journal',json={'outcome':'missed'}).status_code==404
            assert other.post(url+'/feedback',json={'value':0}).status_code==404
        token=c.post('/api/readings/'+rid+'/share').json()['token']
        shared=c.post('/api/shared',json={'token':token}).json()
        assert not {'outcome','feedback','journal'}.intersection(shared)
        assert 'journal' not in shared['data']
        assert shared['data']['answer']['summary']=='English test summary'
        assert shared['data']['language']=='en'
        assert shared['data']['planets'][0]['name']=='Солнце'
        assert c.get('/api/archive').json()[0]['id']==rid

@pytest.fixture
def db_schema(monkeypatch):
    schema='test_'+secrets.token_hex(8)
    url=os.environ.get('HORARY_DATABASE_URL') or os.environ['DATABASE_URL']
    if os.getenv('HORARY_TEMP_TABLES')=='1':
        # Single-connection fixture for sequential tests on restricted preview DBs.
        from contextlib import contextmanager
        with psycopg.connect(url,row_factory=dict_row) as db, db.transaction(force_rollback=True):
            db.execute('SET LOCAL search_path TO pg_temp')
            @contextmanager
            def temporary():
                with db.transaction():
                    yield db
            monkeypatch.setattr(storage,'connect',temporary)
            storage.migrate()
            yield temporary
        return
    with psycopg.connect(url) as db:db.execute(f'CREATE SCHEMA {schema}')
    def connect():
        conn=psycopg.connect(url,row_factory=dict_row,connect_timeout=10)
        conn.execute(f'SET LOCAL search_path TO {schema}')
        return conn
    monkeypatch.setattr(storage,'connect',connect)
    storage.migrate()
    yield connect
    with psycopg.connect(url) as db:db.execute(f'DROP SCHEMA {schema} CASCADE')

def test_parallel_limit_and_monthly_ceiling(db_schema):
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(lambda _:storage.reserve('owner','ip','question'),range(4)))
    assert results.count(None)==1 and results.count('rate')==3
    with db_schema() as db:
        assert db.execute('SELECT reservations FROM quota').fetchone()['reservations']==1
        db.execute('UPDATE quota SET reservations=380')
    assert storage.reserve('new-owner','new-ip','new-question')=='budget'
    with db_schema() as db:
        assert db.execute('SELECT reservations FROM quota').fetchone()['reservations']==380

def test_parallel_daily_limit_counts_repeated_questions(db_schema):
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(lambda i:storage.reserve('owner',f'ip-{i}','same-question'),range(12)))
    assert results.count(None)==10 and results.count('daily')==2
    with db_schema() as db:
        assert db.execute('SELECT reservations FROM quota').fetchone()['reservations']==10
        db.execute("UPDATE throttle SET touched=now()-interval '25 hours' WHERE key='o:owner'")
    assert storage.reserve('owner','new-ip','same-question') is None
    assert storage.reserve('owner','another-ip','same-question')=='daily'

def test_legacy_attempt_counts_and_minute_limit_preserved(db_schema):
    with db_schema() as db:
        db.execute("INSERT INTO throttle(key) VALUES ('o:owner')")
    assert storage.reserve('owner','ip','question') is None
    assert storage.reserve('owner','ip','different-question')=='rate'
    for i in range(8):
        assert storage.reserve('owner',f'other-{i}','question') is None
    assert storage.reserve('owner','last-ip','question')=='daily'
    with db_schema() as db:
        assert db.execute('SELECT reservations FROM quota').fetchone()['reservations']==9

@pytest.mark.parametrize('model', ['gpt-4.1-mini-2025-04-14', 'gpt-4.1-2025-04-14'])
def test_archive_privacy_sharing_deletion_with_stubbed_ai(db_schema,monkeypatch,model):
    import app as web
    from fastapi.testclient import TestClient
    monkeypatch.setenv('AI_PAUSED','0')
    monkeypatch.setenv('OPENAI_API_KEY','test-only-not-a-real-key')
    monkeypatch.setenv('SESSION_SECRET','test-only-secret')
    monkeypatch.setenv('HORARY_AI_MODEL',model)
    class Reply:
        def raise_for_status(self):pass
        def json(self):
            import json
            answer={'status':'ok','summary':'Тестовый текст, не реальный ответ ИИ.','factors':[{'text':'Тестовая ссылка на факт.','fact_id':'p0','rule_id':'H005'}],'reflection':'Какие факты вам известны?'}
            return {'choices':[{'finish_reason':'stop','message':{'content':json.dumps(answer)}}],'usage':{}}
    class FakeClient:
        def __init__(self,**kwargs):pass
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def post(self,*args,**kwargs):
            assert kwargs['json']['model']==model
            return Reply()
    with TestClient(web.app,base_url='https://testserver') as a, TestClient(web.app,base_url='https://testserver') as b:
        monkeypatch.setattr(web.httpx,'Client',FakeClient)
        a.get('/'); b.get('/')
        r=a.post('/api/readings',json={'question':'Как посмотреть на перспективу моей новой работы?','topic':'career','city_id':'5128581','consent':True})
        assert r.status_code==200
        assert r.json()['data']['model']==model
        rid=r.json()['id']
        assert len(a.get('/api/archive').json())==1
        assert b.get('/api/readings/'+rid).status_code==404
        token=a.post('/api/readings/'+rid+'/share').json()['token']
        assert b.post('/api/shared',json={'token':token}).status_code==200
        a.delete('/api/readings/'+rid+'/share')
        assert b.post('/api/shared',json={'token':token}).status_code==404
        a.delete('/api/readings/'+rid)
        assert a.get('/api/readings/'+rid).status_code==404


def test_voice_separate_limits_shared_budget(db_schema):
    assert storage.reserve('owner','ip','',purpose='voice') is None
    assert storage.reserve('owner','ip','question') is None
    assert storage.reserve('owner','ip','',purpose='voice')=='rate'
    for i in range(9):
        assert storage.reserve('owner',f'voice-{i}','',purpose='voice') is None
    assert storage.reserve('owner','last','',purpose='voice')=='daily'
    with db_schema() as db:
        assert db.execute('SELECT reservations FROM quota').fetchone()['reservations']==11
        db.execute('UPDATE quota SET reservations=380')
    assert storage.reserve('other','other','',purpose='voice')=='budget'


def test_journal_summary_scope_and_language_costs(db_schema,monkeypatch):
    import app as web, admin
    from fastapi.testclient import TestClient
    from psycopg.types.json import Jsonb
    monkeypatch.setenv('SESSION_SECRET','unit')
    monkeypatch.setenv('HORARY_ADMIN_PASSWORD_HASH','f'*64)
    with db_schema() as db:
        for i,lang in enumerate(['tr','tr','en','ja']):
            data={'answer':{'summary':'ok'},'model':'gpt-4.1-mini','language':lang,
                  'journal':['pending','missed','happened','happened'][i],
                  'usage':{'prompt_tokens':100,'completion_tokens':100},'admin_test':i==3}
            db.execute("""INSERT INTO reports(id,owner,question,topic,city,data,created,feedback)
                VALUES (%s,%s,'sample','career','City',%s,now()-(%s * interval '1 day'),1)""",
                (str(i),lang,Jsonb(data),i))
    with TestClient(web.app) as c:
        c.cookies.set(admin.COOKIE,admin.session_token())
        report=c.get('/api/admin/stats?scope=live').json()
        t=report['totals']
        assert t['answers']==3 and t['returning_archives']==t['returned_later']==t['repeat_questions']==1
        assert t['pending']==t['happened']==t['missed']==1
        assert report['costs']['by_language']['tr']['estimated_total_usd']==pytest.approx(.0004)
        assert sum(d['answers'] for d in report['daily'])==3
        assert report['languages'][0]['rated']==2
        tests=c.get('/api/admin/stats?scope=test').json()
        assert tests['totals']['answers']==1 and tests['totals']['returning_archives']==0
        assert set(tests['costs']['by_language'])=={'ja'}


def test_journal_example_is_private_and_preview_only(db_schema,monkeypatch):
    import app as web
    from fastapi.testclient import TestClient
    with TestClient(web.app) as client:
        client.get('/ru')
        url='/api/preview/journal-example'
        monkeypatch.setenv('VERCEL_ENV','production')
        assert client.post(url).status_code==404
        monkeypatch.setenv('VERCEL_ENV','preview')
        monkeypatch.setenv('HORARY_PREVIEW_DATABASE_URL','mocked')
        for _ in range(2):
            assert client.post(url).status_code==200
        rows=client.get('/api/archive').json()
        assert len(rows)==1
        with db_schema() as db:
            assert db.execute("SELECT data->'admin_test' AS test FROM reports").fetchone()['test'] is True
        assert client.get('/api/readings/'+rows[0]['id']).status_code==200


def test_calculator_stats_periods(db_schema):
    from datetime import date
    import calculator_stats
    with db_schema() as db:
        db.execute('''INSERT INTO calculator_visits
        (chart_id, visitor, language, is_test, built, png, svg, requested) VALUES
        ('1','a','ru',false,'2027-01-01 01:00Z','2027-01-01 01:02Z',null,null),
        ('2','a','ru',false,'2027-01-01 01:00Z',null,null,'2027-01-02 01:00Z'),
        ('3','b','fr',false,'2027-01-02 01:00Z',null,'2027-01-02 02:00Z','2027-01-02 03:00Z'),
        ('4','c','ja',false,'2027-01-07 01:00Z','2027-01-08 00:00Z',null,null),
        ('5','d','ja',true,'2027-01-07 01:00Z',null,null,null),
        ('6','e','ja',false,'2026-12-31 23:59Z',null,null,null)''')
        db.execute("""UPDATE calculator_visits SET source='google',article='/ru/articles/methods' WHERE visitor='a'""")
        db.execute("""INSERT INTO calculator_visits(chart_id,visitor,language,is_test,built,is_open,source,article)
          VALUES ('7','z','ru',false,'2027-01-01 01:00Z',true,'google','/ru/articles/methods'),
                 ('8','a','ru',false,'2027-01-01 01:00Z',true,'google','/ru/articles/methods')""")
        periods=calculator_stats.summary(db,'live',date(2027,1,8))['periods']
        assert periods['week']['arrivals']==4
        for dim,key,value in [('sources','source','google'),('articles','article','/ru/articles/methods'),('languages','language','ru'),('paths','source','google')]:
            row=next(r for r in periods['week'][dim] if r[key]==value)
            assert (row['arrivals'],row['google'],row['visitors'],row['requests'])==(2,2,1,1)
        w=periods['week']
        assert (w['charts'],w['visitors'],w['downloads'],w['requests'],w['after_download'])==(4,3,2,2,1)
        assert periods['previous']['visitors']==1 and periods['today']['visitors']==0
        assert periods['all']['downloads']==3
        assert calculator_stats.summary(db,'test',date(2027,1,8))['periods']['all']['visitors']==1

def test_journey_private_aggregates(db_schema,monkeypatch):
    import journey,app
    from fastapi.testclient import TestClient
    monkeypatch.setenv('SESSION_SECRET','test-session')
    monkeypatch.delenv('VERCEL',raising=False)
    monkeypatch.setenv('VERCEL_ENV','preview')
    with TestClient(app.app) as c:
        def post(step,path='/en/does-he-love-me',**kw):
            assert c.post('/api/journey',json={'step':step,'page':path,**kw}).status_code==204
        post('open')
        assert 'ah_stats' not in c.cookies
        c.headers.update({'x-calculator-analytics':'test','x-calculator-source':'google',
                          'x-calculator-article':'/en/articles/methods','x-vercel-ip-country':'DE'})
        post('open','/en/articles/methods')
        post('open','/en/PRIVATE')
        post('open')
        post('start')
        post('submit',duration=12000)
        post('fail',reason='limit')
        post('submit')
        post('answer')
        post('read',duration=22000)
        with db_schema() as db:
            assert not journey.summary(db,'live','TRUE')['groups']
            stats=journey.summary(db,'test','TRUE')
            groups=stats['groups']
            assert len(groups['page'])==2
            assert groups['country'][0]['label']=='DE'
            assert groups['error'][0]['errors']==1
            assert groups['total'][0]['seconds_read']==22
            assert groups['total'][0]['seconds_to_submit']==12
            assert groups['article'][0]['answers']==1
            assert 'PRIVATE' not in str(stats)
        assert c.delete('/api/journey').status_code==204
        assert 'ah_stats' not in c.cookies


def test_ai_referrals_preview(db_schema,monkeypatch):
    import journey,app,calculator_stats
    from fastapi.testclient import TestClient
    monkeypatch.setenv('SESSION_SECRET','test-session')
    monkeypatch.delenv('VERCEL',raising=False)
    monkeypatch.setenv('VERCEL_ENV','preview')
    with TestClient(app.app) as c:
        for source in (*calculator_stats.AI_SERVICES,'PRIVATE'):
            for step in ('open','start','submit','answer'):
                r=c.post('/api/journey',headers={'x-calculator-analytics':'test','x-calculator-source':source},
                        json={'page':'/en/articles/can-chatgpt-read-horary','step':step})
                assert r.status_code==204
        with db_schema() as db:
            rows=journey.summary(db,'test','TRUE')['groups']['ai_service']
            assert {r['label'] for r in rows}==set(calculator_stats.AI_SERVICES)
            assert all(r['answers']==r['opens']==1 for r in rows)
            assert not journey.summary(db,'live','TRUE')['groups']
