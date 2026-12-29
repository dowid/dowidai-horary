import json
import re
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
import app as web
import i18n
import seo
from scripts.translate_locales import Copy, EXTRA


@pytest.mark.parametrize('lang', [x for x in i18n.LANGUAGES if x not in ('ru','en')])
def test_complete_language_journey_and_chart(lang):
    with TestClient(web.app) as client:
        for path in seo.PATHS:
            r = client.get('/'+lang+path)
            assert r.status_code == 200
            assert f'<html lang="{lang}">' in r.text
            assert f'href="{seo.BASE}/{lang}{path}"' in r.text
            assert re.search(r'content="width=device-width,\s*initial-scale=1"',r.text)
            assert all(f'hreflang="{code}"' in r.text for code in i18n.LANGUAGES)
            assert f'href="/{lang}/about"' in r.text
            content = re.sub(r'<div class="language-links">.*?</div>', '', r.text)
            assert not re.search(r'href="/(en|ru)/(about|articles|technical)',content)
            assert all(f'href="/{code}{path}" lang="{code}"' in r.text for code in i18n.LANGUAGES)
        demo = client.get('/api/demo',headers={'X-Horary-Language':lang}).json()
        ru = client.get('/api/demo').json()
        assert demo['data']['language']==lang
        assert demo['data']['planets'][0]['name']==i18n.technical_text('Солнце',lang)
        assert demo['data']['planets'][0]['name']!='Солнце'
        assert demo['data']['houses']==ru['data']['houses']
        if lang!='uk': assert not re.search('[А-Яа-яЁё]',json.dumps(demo['data'],ensure_ascii=False))
        error = client.post('/api/readings',json={},headers={'X-Horary-Language':lang})
        assert error.status_code == 422
        assert error.json()['detail']==i18n.translate('Проверьте заполнение формы.',lang)


@pytest.mark.parametrize('lang',[x for x in i18n.LANGUAGES if x not in ('ru','en')])
def test_catalogs_cover_every_public_string_and_preserve_variables(lang):
    messages = i18n.catalog(lang)
    assert set(i18n.catalog('en')) <= set(messages)
    for key,value in i18n.catalog('en').items():
        assert sorted(re.findall(r'\{\w+\}',value)) == sorted(re.findall(r'\{\w+\}',messages[key]))
    copy = Copy()
    for path in Path('static/en').rglob('*.html'): copy.feed(path.read_text(encoding='utf-8'))
    assert copy.strings <= set(messages)
    assert set(EXTRA) <= set(messages)
    assert set(i18n.technical_catalog('en')) <= set(i18n.technical_catalog(lang))


def test_every_registered_locale_has_complete_tools_and_journal():
    import calculator_ui
    import guides
    import observatory
    import sky_ui
    from editorial import RELATIONS
    journal = Path('static/journal.js').read_text(encoding='utf8')
    admin = Path('static/admin.js').read_text(encoding='utf8')
    for lang, meta in i18n.LANGUAGES.items():
        assert meta['locale'].split('-')[0] == lang and meta['prompt_language']
        assert set(calculator_ui.COPY['en']) <= set(calculator_ui.COPY[lang])
        assert len(guides.REL_COPY[lang]) == len(RELATIONS)
        assert all(len(row) == 3 for row in guides.REL_COPY[lang])
        for catalog in (guides.MORE, observatory.TEXT, sky_ui.LABELS, sky_ui.EXTRA):
            assert len(catalog[lang]) == len(catalog['en']), lang
        assert all(key in guides.SEARCH_COPY[lang] for key in ('','/horary-calculator','/relationship-horary'))
        journal_line = next(line for line in journal.splitlines() if line.strip().startswith(lang+':'))
        assert journal_line.count('|') == 14, lang
        assert lang+':' in admin and meta['name'] in admin
        assert len(guides.copy_for(lang)['articles']) == len(guides.LESSONS)
