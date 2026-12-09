import json
import re
from xml.etree import ElementTree as ET
from fastapi.testclient import TestClient
import app as web
import seo
import i18n
from editorial import NEW_SLUGS, ARTICLE_DATES


def test_sitemap_and_all_public_metadata():
    with TestClient(web.app) as c:
        r=c.get('/sitemap.xml')
        root=ET.fromstring(r.text)
        urls=root.findall('{*}url')
        assert len(urls)==len(seo.PATHS)*len(i18n.LANGUAGES)
        for entry in urls:
            url=entry.find('{*}loc').text
            assert url.startswith(seo.BASE)
            assert len(entry.findall('{*}link'))==len(i18n.LANGUAGES)+1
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
                assert article['headline'] in text
                assert ARTICLE_DATES[slug] == article['datePublished']
                assert text.count('<h1>')==1
                assert 'https://' in text
                assert 'href="/'+lang+'"' in text
        assert c.get('/en/articles/not-a-real-article').status_code==404
