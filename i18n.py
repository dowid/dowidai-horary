"""Locale registry and server-rendered pages. Add a catalog and content folder per locale."""
import copy
import os
import seo
import sky_ui
from editorial import RELATIONS, SKY
import guides
import json
from functools import lru_cache
from html import escape, unescape
import re
from urllib.parse import urlencode
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).parent
LANGUAGES = {
    'ru': {'name': 'Русский', 'locale': 'ru-RU', 'prompt_language':'русском'},
    'en': {'name': 'English', 'locale': 'en-US', 'prompt_language':'английском'},
    'de': {'name': 'Deutsch', 'locale': 'de-DE', 'prompt_language':'немецком'},
    'fr': {'name': 'Français', 'locale': 'fr-FR', 'prompt_language':'французском'},
    'es': {'name': 'Español', 'locale': 'es-ES', 'prompt_language':'испанском'},
    'pt': {'name': 'Português', 'locale': 'pt-BR', 'prompt_language':'португальском (Бразилия)'},
    'tr': {'name': 'Türkçe', 'locale': 'tr-TR', 'prompt_language':'турецком'},
    'it': {'name': 'Italiano', 'locale': 'it-IT', 'prompt_language':'итальянском'},
    'pl': {'name': 'Polski', 'locale': 'pl-PL', 'prompt_language':'польском'},
    'uk': {'name': 'Українська', 'locale': 'uk-UA', 'prompt_language':'украинском'},
    'nl': {'name': 'Nederlands', 'locale': 'nl-NL', 'prompt_language':'нидерландском'},
    'cs': {'name': 'Čeština', 'locale': 'cs-CZ', 'prompt_language':'чешском'},
    'az': {'name': 'Azərbaycanca', 'locale': 'az-AZ', 'prompt_language':'азербайджанском (латиница)'},
    'el': {'name': 'Ελληνικά', 'locale': 'el-GR', 'prompt_language':'греческом'},
    'ro': {'name': 'Română', 'locale': 'ro-RO', 'prompt_language':'румынском'},
    'ja': {'name': '日本語', 'locale': 'ja-JP', 'prompt_language':'японском'},
}


def language(request):
    value = request.headers.get('x-horary-language', 'ru')
    return value if value in LANGUAGES else 'ru'


@lru_cache(maxsize=16)
def catalog(lang):
    if lang == 'ru':
        return {}
    return json.loads((ROOT / 'static' / 'locales' / (lang + '.json')).read_text(encoding='utf-8'))


def translate(value, lang):
    return catalog(lang).get(value, value)


class Page(HTMLParser):
    def __init__(self, lang):
        super().__init__(convert_charrefs=True)
        self.lang, self.parts = lang, []

    def handle_decl(self, decl):
        self.parts.append('<!' + decl + '>')

    def handle_starttag(self, tag, attrs):
        if tag == 'link' and dict(attrs).get('rel') in ('canonical','alternate'):
            return
        out = []
        for key, value in attrs:
            if value is None:
                out.append(key)
                continue
            if key in ('aria-label', 'placeholder', 'title', 'alt') or (key == 'content' and dict(attrs).get('name') == 'description'):
                value = translate(value, self.lang)
            if tag == 'html' and key == 'lang':
                value = self.lang
            if key == 'href' and (value == '/' or value.split('#')[0] in ('/about', '/technical', '/articles') or value.startswith('/articles/')):
                value = '/' + self.lang + ('' if value == '/' else value)
            out.append(f'{key}="{escape(value, quote=True)}"')
        self.parts.append('<' + tag + (' ' + ' '.join(out) if out else '') + '>')

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        self.parts.append('</' + tag + '>')

    def handle_data(self, data):
        stripped = data.strip()
        translated = translate(stripped, self.lang)
        self.parts.append(escape(data.replace(stripped, translated, 1) if stripped else data, quote=False))


from editorial import extra_articles, translations

PIN_LABEL = {
    'en':'Save on Pinterest', 'ru':'Сохранить в Pinterest', 'fr':'Enregistrer sur Pinterest',
    'de':'Auf Pinterest merken', 'es':'Guardar en Pinterest', 'pt':'Salvar no Pinterest',
    'tr':"Pinterest’te kaydet", 'it':'Salva su Pinterest', 'pl':'Zapisz na Pintereście',
    'uk':'Зберегти в Pinterest', 'nl':'Bewaren op Pinterest', 'cs':'Uložit na Pinterest',
    'ja':'Pinterest に保存', 'az':'Pinterest-də saxla', 'el':'Αποθήκευση στο Pinterest',
    'ro':'Salvează pe Pinterest',
}


def add_pin(html, lang, path):
    heading = re.search(r'<h1\b[^>]*>(.*?)</h1>', html, re.S)
    if not heading:
        return html
    title = ' '.join(unescape(re.sub('<[^>]+>', ' ', heading[1])).split())
    slug = path.split('/')[-1]
    media = f'static/pins/{slug}.jpg'
    if lang != 'en' or not (ROOT / media).is_file():
        media = 'static/og-card.png'
    tags = urlencode(dict(utm_source='pinterest', utm_medium='social',
                          utm_campaign='horary_save', utm_content=f'{slug}_{lang}'))
    params = urlencode(dict(url=f'{seo.BASE}/{lang}{path}?{tags}',
                            media=f'{seo.BASE}/{media}', description=title))
    button = (f'<a class="pinterest-save" href="https://www.pinterest.com/pin/create/button/?{escape(params)}" '
              f'target="_blank" rel="noopener noreferrer nofollow">{PIN_LABEL[lang]}</a>')
    return html[:heading.end()] + button + html[heading.end():]

def page(filename, lang, path=''):
    from observatory import TEXT
    codes = translations(path, LANGUAGES)
    default = 'en' if 'en' in codes else codes[0]
    if path.strip('/') in SKY or path.removeprefix('/articles/') in extra_articles(lang) or path.split('/')[-1] in guides.FIELD + guides.LESSONS + guides.FEATURES + (guides.LONDON,):
        filename = 'articles/methods.html'
    source = ROOT / 'static' / filename
    localized = ROOT / 'static' / lang / filename
    if lang != 'ru' and localized.exists():
        source = localized
    elif lang != 'ru' and (ROOT / 'static/en' / filename).exists():
        source = ROOT / 'static/en' / filename
    parser = Page(lang)
    parser.feed(source.read_text(encoding='utf-8'))
    html = ''.join(parser.parts)
    html = sky_ui.apply(guides.apply(html, lang, path),lang,path)
    if not path and os.getenv('VERCEL_ENV') == 'production':
        html = html.replace('</head>', '<meta name="msvalidate.01" content="88A343F4AFD64FC53DDA58EE0EA339E7"></head>', 1)
    if lang == 'en' and not path and os.getenv('VERCEL_ENV') == 'production':
        # Page ownership for the Ask Horary listing in Astrology Apps Directory.
        html = html.replace('</head>', '<meta name="mystic-verification" content="mystic-5185946d49dce03b33fcae3d03e51a4be163"></head>', 1)
    labels = TEXT[lang]
    html = html.replace('</head>',f'<link rel="manifest" href="/manifest/{lang}.webmanifest"><meta name="theme-color" content="#184737"></head>',1)
    html = html.replace('<button id="pngBtn"',f'<button type="button" id="safeCard" data-share="{escape(labels[22])}">{escape(labels[23])} ↓</button><button id="pngBtn"',1)
    html = html.replace('<button id="demoBtn"', f'<a class="tools-jump" href="/{lang}#freeTools">{escape(labels[0])} ↓</a><button id="demoBtn"',1)
    html = html.replace('id="questionForm"',f'id="questionForm" data-retry="{escape(labels[21])}"',1)
    html = html.replace('/static/journal.js?v=1','/static/journal.js?v=2').replace('/static/app.js?v=journey1','/static/app.js?v=locales2').replace('/static/voice.js?v=analytics1','/static/voice.js?v=tools1')
    options = ''.join(f'<option value="{code}"'+(' selected' if code == lang else '')+f'>{info["name"]}</option>' for code, info in LANGUAGES.items() if code in codes)
    picker_label = {'ru':'Язык','en':'Language','de':'Sprache','fr':'Langue','es':'Idioma','pt':'Idioma','tr':'Dil','it':'Lingua','pl':'Język','uk':'Мова','nl':'Taal','cs':'Jazyk','ja':'言語','az':'Dil','el':'Γλώσσα','ro':'Limbă'}[lang]
    switch = '<label class="language-picker"><span class="sr-only">'+picker_label+'</span><select id="languageSelect" aria-label="'+picker_label+'">'+options+'</select></label>'
    html = html.replace('</nav>', switch+'</nav>', 1)
    # Crawlable links also let visitors change language without JavaScript.
    language_links = ' · '.join(f'<a href="/{code}{path}" lang="{code}" hreflang="{code}">{info["name"]}</a>' for code, info in LANGUAGES.items() if code in codes)
    html = html.replace('</footer>', '<div class="language-links">'+language_links+'</div></footer>', 1)
    scripts = f'<script src="/i18n/{lang}.js?v=2" defer></script><script src="/static/i18n.js?v=1" defer></script>'
    environment = escape(os.getenv('VERCEL_ENV', 'development'), quote=True)
    version = escape(os.getenv('VERCEL_GIT_COMMIT_SHA', 'local')[:12], quote=True)
    articles = escape(json.dumps(seo.ARTICLE_SLUGS + extra_articles(lang)), quote=True)
    languages = escape(json.dumps(list(LANGUAGES)), quote=True)
    scripts += f'<script src="/static/analytics.js?v=ai2" data-environment="{environment}" data-version="{version}" data-tools="{escape(json.dumps(guides.TOOLS+SKY+RELATIONS), quote=True)}" data-articles="{articles}" data-languages="{languages}" defer></script>'
    # i18n must execute before app and voice scripts.
    html = html.replace('<head>', '<head>'+scripts, 1)
    html=html.replace('</head>','<link rel="stylesheet" href="/static/discovery.css"><link rel="stylesheet" href="/static/tools.css"><script src="/static/tools.js" defer></script></head>',1)
    base = seo.BASE
    links = ''.join(f'<link rel="alternate" hreflang="{code}" href="{base}/{code}{path}">' for code in codes)
    links += f'<link rel="alternate" hreflang="x-default" href="{base}/{default}{path}">'
    html = html.replace('</head>', f'<link rel="canonical" href="{base}/{lang}{path}">'+links+'</head>')
    if path.startswith('/articles/'):
        videos = article_videos()
        for video in videos.get(path, []):
            label = escape(video['titles'].get(lang) or video['titles']['en'])
            url = escape(video['url'], quote=True)
            link = (f'<a class="reading-next" href="{url}" target="_blank" '
                    f'rel="noopener noreferrer" hreflang="ru"><span>▶ YouTube · RU · {video["duration"]}</span>'
                    f'<strong>{label} ↗</strong></a>')
            if '<!-- story-video -->' in html and video.get('embed_id'):
                player = (f'<iframe loading="lazy" title="{label}" allowfullscreen '
                          f'referrerpolicy="strict-origin-when-cross-origin" '
                          f'src="https://www.youtube-nocookie.com/embed/{escape(video["embed_id"])}'
                          f'?hl={lang}&amp;cc_lang_pref={lang}&amp;cc_load_policy=1"></iframe>')
                html = html.replace('<!-- story-video -->', player + link, 1)
            else:
                html = html.replace('</article>', link + '</article>', 1)
    html = seo.enhance(html, lang, path, LANGUAGES)
    return add_pin(html, lang, path) if path.startswith('/articles/') else html


@lru_cache(maxsize=1)
def article_videos():
    return json.loads((ROOT / 'content' / 'article_videos.json').read_text(encoding='utf-8'))


@lru_cache(maxsize=16)
def technical_catalog(lang):
    if lang == 'ru':
        return {}
    return json.loads((ROOT / 'locales' / (lang + '.json')).read_text(encoding='utf-8'))


def technical_text(value, lang):
    translations = technical_catalog(lang)
    if value in translations:
        return translations[value]
    # Composed chart labels use a small controlled vocabulary.
    for a, b in translations.items():
        if a.startswith('@'):
            value = value.replace(a[1:], b)
    return value


def localize_chart(data, lang):
    data = copy.deepcopy(data)
    for p in data['planets']:
        for key in ('name', 'sign'):
            p[key] = technical_text(p[key], lang)
    for a in data['aspects']:
        a['name'] = technical_text(a['name'], lang)
    for key in ('warnings', 'limitations'):
        data[key] = [technical_text(s, lang) for s in data[key]]
    data['method'] = technical_text(data['method'], lang)
    if 'events' in data:
        data['events']['selection'] = technical_text(data['events']['selection'], lang)
        for key in ('past', 'future'):
            for e in data['events'][key]:
                e['label'] = technical_text(e['label'], lang)
    return data


def localize_svg(svg, lang):
    # Translate only text and accessibility labels, never coordinates or SVG syntax.
    import re
    from html import unescape
    svg = re.sub(r'>([^<>]+)<', lambda m: '>'+escape(technical_text(unescape(m[1]), lang), quote=False)+'<', svg)
    return re.sub(r'aria-label="([^"]*)"', lambda m: 'aria-label="'+escape(technical_text(unescape(m[1]), lang), quote=True)+'"', svg)
