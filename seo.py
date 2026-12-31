"""Public-page search metadata. Private reports never enter the sitemap."""
import json
import re
from html import escape, unescape
from editorial import REVISED, LOCALE_LAUNCH, RELATIONS, SKY, extra_articles, PRACTICE, TIME_GUIDE, translations, TOOLS, ARTICLE_SLUGS, NEW_SLUGS, ARTICLE_DATES, ARTICLE_UPDATES

# Public proof of host control for IndexNow.
INDEXNOW_KEY = '95cbcc9891ef22192f7484fc63ff7cdc'
BASE = 'https://www.askhorary.app'
PATHS = ('', '/about', '/technical', '/articles') + tuple('/articles/'+s for s in ARTICLE_SLUGS) + tuple('/' + slug for slug in TOOLS+SKY+RELATIONS)


def enhance(html, lang, path, languages=('ru','en')):
    match = re.search(r'<title>(.*?)</title>', html, re.S)
    title = unescape(match[1]) + ' | Ask Horary'
    html = re.sub(r'<title>.*?</title>', '<title>'+escape(title)+'</title>', html, flags=re.S)
    match = re.search(r'<meta name="description" content="([^"]*)">', html)
    description = unescape(match[1]) if match else title
    if not match:
        html = html.replace('</head>','<meta name="description" content="'+escape(description,quote=True)+'"></head>')
    url = BASE + '/' + lang + path
    locale = languages[lang]['locale'].replace('-','_') if isinstance(languages,dict) else {'ru':'ru_RU','en':'en_US'}[lang]
    metadata = {'og:title':title, 'og:description':description, 'og:url':url, 'og:type':'website', 'og:site_name':'Ask Horary', 'og:locale':locale, 'og:image':BASE+'/static/og-card.png', 'og:image:width':'1200', 'og:image:height':'630', 'og:image:alt':title}
    tags = ''.join('<meta property="'+key+'" content="'+escape(value,quote=True)+'">' for key,value in metadata.items())
    tags += '<meta name="twitter:card" content="summary_large_image">'
    structured = {'@context':'https://schema.org','@type':'WebSite','name':'Ask Horary','url':BASE,'inLanguage':list(languages)}
    tags += '<script type="application/ld+json">'+json.dumps(structured,ensure_ascii=False).replace('<','\u003c')+'</script>'
    slug = path.removeprefix('/articles/')
    if slug in PRACTICE or slug == TIME_GUIDE or slug in NEW_SLUGS + REVISED or (lang, slug) in ARTICLE_UPDATES:
        article = {'@context':'https://schema.org', '@type':'Article', 'headline':title.removesuffix(' | Ask Horary'), 'description':description, 'inLanguage':lang, 'datePublished':ARTICLE_DATES.get(slug, '2026-10-23'), 'mainEntityOfPage':url, 'author':{'@type':'Organization','name':'Ask Horary','url':BASE+'/'+lang+'/about'}, 'publisher':{'@type':'Organization','name':'Ask Horary','url':BASE}}
        if lang in LOCALE_LAUNCH:
            article['datePublished'] = max(article['datePublished'], LOCALE_LAUNCH[lang])
        if slug in REVISED:
            article['dateModified'] = '2026-12-29'
        if (lang, slug) in ARTICLE_UPDATES:
            article['dateModified'] = ARTICLE_UPDATES[(lang, slug)]
            article['image'] = BASE+'/static/articles/demo-career-chart.svg'
        tags += '<script type="application/ld+json">'+json.dumps(article,ensure_ascii=True)+'</script>'
    html = html.replace('</head>',tags+'</head>')
    def brand(match):
        opening = re.sub(r' aria-label="[^"]*"','',match[1])
        return opening+'<img src="/static/logo.svg" width="40" height="40" alt=""><span>Ask Horary</span></a>'
    return re.sub(r'(<a\b[^>]*class="brand"[^>]*>).*?</a>',brand,html,flags=re.S)


def sitemap(languages):
    rows=[]
    for lang in languages:
        for path in PATHS + tuple('/articles/'+s for s in extra_articles(lang)):
            codes = translations(path, languages)
            default = 'en' if 'en' in codes else codes[0]
            links=''.join(f'<xhtml:link rel="alternate" hreflang="{code}" href="{BASE}/{code}{path}"/>' for code in codes)
            links+=f'<xhtml:link rel="alternate" hreflang="x-default" href="{BASE}/{default}{path}"/>'
            date = ARTICLE_UPDATES.get((lang,path.removeprefix('/articles/')), ARTICLE_DATES.get(path.removeprefix('/articles/')))
            if path.strip('/') in RELATIONS+SKY or path in ('','/relationship-horary','/horary-calculator'):
                date = '2026-12-28' if path.strip('/') in SKY or not path else '2026-12-25'
            if (lang, path) in {('it','/horary-calculator'),('en','/horary-calculator'),
                               ('it','/planetary-positions'),('en','/planetary-positions'),('es','/planetary-positions')}:
                date = '2026-12-29'
            if path in ('','/articles','/relationship-horary') or path.strip('/') in SKY+RELATIONS or path.removeprefix('/articles/') in REVISED:
                date = '2026-12-29'
            if path in ('','/articles'):
                date = '2026-12-30'
            if lang in LOCALE_LAUNCH:
                date = max(date or '', LOCALE_LAUNCH[lang])
            modified = f'<lastmod>{date}</lastmod>' if date else ''
            rows.append(f'<url><loc>{BASE}/{lang}{path}</loc>{modified}{links}</url>')
    return '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">'+''.join(rows)+'</urlset>'
