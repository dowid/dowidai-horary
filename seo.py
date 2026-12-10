"""Public-page search metadata. Private reports never enter the sitemap."""
import json
import re
from html import escape, unescape
from editorial import ARTICLE_SLUGS, NEW_SLUGS, ARTICLE_DATES, ARTICLE_UPDATES

BASE = 'https://www.askhorary.app'
PATHS = ('', '/about', '/technical', '/articles') + tuple('/articles/'+s for s in ARTICLE_SLUGS)


def enhance(html, lang, path, languages=('ru','en')):
    if not path:
        title = 'Ask Horary — хорарная карта онлайн и объяснение вопроса' if lang == 'ru' else 'Ask Horary — Online Horary Astrology Chart & Interpretation'
        description = ('Постройте хорарную карту по вопросу, городу и времени. Расчёт Swiss Ephemeris, объяснение ИИ и статьи о методах и ограничениях астрологии.' if lang == 'ru' else 'Create a horary astrology chart for your question, city and time. Swiss Ephemeris calculations, AI explanations, and guides to methods and limitations.')
        localized = {
            'de': ('Ask Horary: Stundenastrologie und Fragehoroskop online', 'Erstelle ein Fragehoroskop mit Frage, Ort und Zeitpunkt. Berechnungen mit Swiss Ephemeris, KI-Erklärungen und verständliche Artikel über Methoden und Grenzen.'),
            'fr': ('Ask Horary : thème d’astrologie horaire en ligne', 'Créez un thème horaire à partir de votre question, de votre ville et du moment. Calculs Swiss Ephemeris, explications par IA et articles sur les méthodes et leurs limites.'),
            'es': ('Ask Horary: carta de astrología horaria en línea', 'Crea una carta horaria con tu pregunta, ciudad y momento. Cálculos de Swiss Ephemeris, explicaciones con IA y artículos sobre los métodos y sus límites.'),
        }
        if lang not in ('ru','en'):
            import i18n
            title, description = localized.get(lang, (i18n.translate(title,lang), i18n.translate(description,lang)))
        html = re.sub(r'<title>.*?</title>', '<title>'+escape(title)+'</title>', html, flags=re.S)
        html = re.sub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="'+escape(description, quote=True)+'">', html)
    else:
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
    if slug in NEW_SLUGS or (lang, slug) in ARTICLE_UPDATES:
        article = {'@context':'https://schema.org', '@type':'Article', 'headline':title.removesuffix(' | Ask Horary'), 'description':description, 'inLanguage':lang, 'datePublished':ARTICLE_DATES.get(slug, '2026-10-23'), 'mainEntityOfPage':url, 'author':{'@type':'Organization','name':'Ask Horary','url':BASE+'/'+lang+'/about'}, 'publisher':{'@type':'Organization','name':'Ask Horary','url':BASE}}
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
        for path in PATHS:
            links=''.join(f'<xhtml:link rel="alternate" hreflang="{code}" href="{BASE}/{code}{path}"/>' for code in languages)
            links+=f'<xhtml:link rel="alternate" hreflang="x-default" href="{BASE}/en{path}"/>'
            date = ARTICLE_UPDATES.get((lang,path.removeprefix('/articles/')), ARTICLE_DATES.get(path.removeprefix('/articles/')))
            modified = f'<lastmod>{date}</lastmod>' if date else ''
            rows.append(f'<url><loc>{BASE}/{lang}{path}</loc>{modified}{links}</url>')
    return '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">'+''.join(rows)+'</urlset>'
