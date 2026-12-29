import json
import re
from html import escape
from fastapi.testclient import TestClient
import app
import guides
import i18n
from calculator_stats import attribution
from editorial import PRACTICE, LIMITED


def test_search_snippets_and_practice_articles(monkeypatch):
    monkeypatch.setenv('VERCEL_ENV','preview')
    with TestClient(app.app) as client:
        for lang in i18n.LANGUAGES:
            for path in ('', '/horary-calculator', '/relationship-horary'):
                title, desc = guides.SEARCH_COPY[lang][path]
                html = client.get('/'+lang+path).text
                assert '<title>'+escape(title)+' | Ask Horary</title>' in html
                assert html.count('name="description"') == 1
                assert 'name="description" content="'+escape(desc)+'"' in html
                assert 'property="og:description" content="'+escape(desc)+'"' in html
            for slug in PRACTICE:
                url = f'/{lang}/articles/{slug}'
                result = client.get(url)
                attr = attribution({'x-calculator-source':'google', 'x-calculator-article':url})
                if lang not in LIMITED[slug]:
                    assert result.status_code == 404 and attr == ('google','')
                    continue
                assert result.status_code == 200 and attr == ('google',url)
                assert 'noindex' in result.headers['x-robots-tag']
                html = result.text
                assert html.count('<h1>') == 1 and html.count('rel="alternate"') == 3
                assert 'hreflang="en"' not in html
                schema = [json.loads(s) for s in re.findall(r'<script type="application/ld\+json">(.*?)</script>',html)]
                assert schema[-1]['@type']=='Article' and schema[-1]['inLanguage']==lang
                target, anchor = re.search(r'class="guide-action" href="([^#]+)#([^"]+)"',html).groups()
                assert f'id="{anchor}"' in client.get(target).text
                for page in ('','/articles','/horary-calculator','/relationship-horary'):
                    assert f'href="{url}"' in client.get('/'+lang+page).text
