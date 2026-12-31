import re
from html import unescape
from urllib.parse import parse_qs, urlsplit

import i18n
import calculator_stats


def test_pinterest():
    assert calculator_stats.attribution({'x-calculator-source':'pinterest'}) == ('pinterest', '')
    for lang in i18n.LANGUAGES:
        path = '/articles/william-lilly-great-fire-of-london'
        html = i18n.page('articles/methods.html', lang, path)
        href, = re.findall(r'class="pinterest-save" href="([^"]+)"', html)
        args = parse_qs(urlsplit(unescape(href)).query)
        target = urlsplit(args['url'][0])
        assert target.path == '/' + lang + path
        assert parse_qs(target.query)['utm_campaign'] == ['horary_save']
        assert args['description'][0].strip()
        assert (i18n.ROOT / urlsplit(args['media'][0]).path[1:]).is_file()
        assert i18n.PIN_LABEL[lang] in html
        assert 'pinterest-save' not in i18n.page('index.html', lang)
