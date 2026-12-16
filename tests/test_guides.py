import re
import pytest
from fastapi.testclient import TestClient
import app
import guides
import i18n


@pytest.mark.parametrize('lang', i18n.LANGUAGES)
def test_practice_pages(lang, monkeypatch):
    monkeypatch.setenv('VERCEL_ENV','preview')
    data = guides.copy_for(lang)
    assert len(set(data['questions'])) == 25
    assert all(10 <= len(q) <= 500 for q in data['questions'])
    with TestClient(app.app) as c:
        top = c.get('/'+lang)
        assert top.headers['x-robots-tag'] == 'noindex, nofollow'
        assert top.text.count('class="guide-pick"') == 3
        assert top.text.count('<template id="sample-list">') == 1
        chart = c.get(f'/examples/{lang}/chart.svg')
        assert chart.status_code == 200 and '07°' in chart.text
        if lang not in ('uk','ru'):
            assert not re.search('[а-яА-Я]',chart.text)
        for slug in guides.TOOLS:
            url = f'/{lang}/{slug}'
            assert f'href="{url}"' in top.text
            c.cookies.clear()
            page = c.get(url)
            assert page.cookies.get('horary_owner')
            assert page.text.count('id="questionForm"') == 1
            assert page.text.count('class="guide-pick"') == 1
            assert f'/examples/{lang}/chart.svg' in page.text
        article = c.get(f'/{lang}/articles/25-horary-questions')
        assert article.text.count(f'href="/{lang}#sample-') == 25
        assert 'id="questionForm"' not in article.text
