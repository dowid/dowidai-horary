import json
from html import unescape
import re
from xml.etree import ElementTree as ET
from fastapi.testclient import TestClient
import app as web
import seo
import i18n
from editorial import LOCALE_LAUNCH, LIMITED, NEW_SLUGS, ARTICLE_DATES, TIME_LANGS, TIME_PATH


def test_root_redirect_preserves_campaign_and_existing_archive():
    with TestClient(web.app) as c:
        c.cookies.set('horary_owner', 'a'*64)
        r = c.get('/?utm_source=example&utm_campaign=a%20b', follow_redirects=False)
        assert r.status_code == 308
        assert r.headers['location'] == '/ru?utm_source=example&utm_campaign=a%20b'
        assert '#' not in r.headers['location']  # browsers inherit the original share fragment
        r = c.get(r.headers['location'])
        assert r.status_code == 200
        assert 'set-cookie' not in r.headers
        assert c.cookies.get('horary_owner') == 'a'*64
    with TestClient(web.app) as c:
        assert c.get('/').cookies.get('horary_owner')


def test_worked_examples_and_locale_specific_modification_dates():
    with TestClient(web.app) as c:
        for slug in ('methods', 'what-is-horary'):
            html = c.get('/ru/articles/'+slug).text
            assert html.count('id="worked-example"') == 1
            assert 'href="/ru#questionForm"' in html
            assert '/static/articles/demo-career-chart.svg' in html
            schemas = [json.loads(s) for s in re.findall(r'<script type="application/ld\+json">(.*?)</script>',html)]
            article = next(s for s in schemas if s['@type']=='Article')
            assert article['dateModified'] == '2026-12-09'
            assert article['datePublished'] == '2026-10-23'
            assert 'id="worked-example"' not in c.get('/en/articles/'+slug).text
        sitemap = ET.fromstring(c.get('/sitemap.xml').text)
        rows = {r.find('{*}loc').text:r for r in sitemap}
        assert rows[seo.BASE+'/ru/articles/methods'].find('{*}lastmod').text == '2026-12-09'
        assert rows[seo.BASE+'/en/articles/methods'].find('{*}lastmod') is None


def test_sitemap_and_all_public_metadata():
    with TestClient(web.app) as c:
        r=c.get('/sitemap.xml')
        root=ET.fromstring(r.text)
        urls=root.findall('{*}url')
        assert len(urls)==len(seo.PATHS)*len(i18n.LANGUAGES)+sum(map(len, LIMITED.values()))
        for entry in urls:
            url=entry.find('{*}loc').text
            assert url.startswith(seo.BASE)
            if url.endswith('/horary-calculator') or url.removeprefix(seo.BASE+'/') in i18n.LANGUAGES:
                expected_date = '2026-12-25' if url.endswith('/horary-calculator') else '2026-12-30'
                if url.endswith(('/en/horary-calculator','/it/horary-calculator')):
                    expected_date = '2026-12-29'
                assert entry.find('{*}lastmod').text == max(expected_date, LOCALE_LAUNCH.get(url.split('/')[3], ''))
            expected = LIMITED.get(url.split('/')[-1], i18n.LANGUAGES)
            assert len(entry.findall('{*}link'))==len(expected)+1
            response=c.get(url.removeprefix(seo.BASE))
            assert response.status_code==200
            text=response.text
            assert f'<link rel="canonical" href="{url}">' in text
            assert f'property="og:url" content="{url}"' in text
            assert text.count('rel="canonical"')==1
            assert '/static/logo.svg' in text
            assert 'dowidai-horary.vercel.app' not in text
            structured=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',text)[1])
            assert structured['name']=='Ask Horary'
        assert 'Sitemap: '+seo.BASE+'/sitemap.xml' in c.get('/robots.txt').text
        assert c.get('/admin').headers['x-robots-tag']=='noindex, nofollow'
        assert c.get('/static/index.html').headers['x-robots-tag']=='noindex, follow'
        assert c.get('/static/og-card.png').status_code==200


def test_new_articles_are_linked_localized_and_structured():
    with TestClient(web.app) as c:
        for lang in i18n.LANGUAGES:
            listing = c.get(f'/{lang}/articles').text
            home = c.get(f'/{lang}').text
            for slug in NEW_SLUGS:
                path = f'/{lang}/articles/{slug}'
                assert f'href="{path}"' in listing
                assert f'href="{path}"' in home
                text = c.get(path).text
                schemas = [json.loads(s) for s in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text)]
                article = next(s for s in schemas if s['@type']=='Article')
                assert article['inLanguage']==lang
                assert article['mainEntityOfPage']==seo.BASE+path
                assert article['headline'] in unescape(text)
                assert max(ARTICLE_DATES[slug], LOCALE_LAUNCH.get(lang,'')) == article['datePublished']
                assert text.count('<h1>')==1
                assert 'https://' in text
                assert 'href="/'+lang+'"' in text
        assert c.get('/en/articles/not-a-real-article').status_code==404


def test_time_article_only_links_published_languages():
    with TestClient(web.app) as c:
        for lang in i18n.LANGUAGES:
            path = '/'+lang+TIME_PATH
            page = c.get(path)
            if lang not in TIME_LANGS:
                assert page.status_code == 404
                continue
            assert page.status_code == 200 and page.text.count('<h1>') == 1
            assert 'aa.usno.navy.mil' in page.text and 'astro.com/swisseph' in page.text
            assert '2026-12-21' in page.text and '/en'+TIME_PATH not in page.text
            for code in TIME_LANGS:
                assert f'hreflang="{code}"' in page.text
            for prefix in ('','/articles','/horary-calculator'):
                assert f'href="{path}"' in c.get('/'+lang+prefix).text
