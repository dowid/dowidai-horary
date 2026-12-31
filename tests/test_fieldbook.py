import re
import swisseph as swe
import guides, i18n, editorial


def test_fieldbook():
    assert len(editorial.FIELD)==10
    for lang in i18n.LANGUAGES:
        rows=guides.field_copy(lang)
        assert len(set(a[0] for a in rows.values()))==10
        for k,row in rows.items():
            assert len(row)==(62 if k=='50-horary-questions' else 8)
            assert all(s.strip() for s in row)
            page=i18n.page('articles/methods.html',lang,'/articles/'+k)
            assert page.count('<h1>')==1 and 'class="lesson fieldbook"' in page
            assert f'/{lang}/horary-calculator' in page
            if k=='50-horary-questions':
                assert page.count('<li>')==50


def test_london_example():
    jd=swe.julday(2027,1,15,12)
    page=i18n.page('articles/methods.html','en','/articles/horary-calculation-method')
    moon=swe.calc_ut(jd,1,swe.FLG_MOSEPH | swe.FLG_SPEED)[0][0]
    for sys in (b'R',b'P'):
        cusps=swe.houses(jd,51.5074,-0.1278,sys)[0]
        for degree in (moon,*cusps[-12:][:2]):
            assert f'{degree:.3f}°' in page
