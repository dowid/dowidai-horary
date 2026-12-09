"""Render bilingual source-linked search articles and their discovery links."""
import json
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ITEMS = json.loads((ROOT / 'content/search_articles.json').read_text(encoding='utf-8'))
ITEMS += json.loads((ROOT / 'content/december_articles.json').read_text(encoding='utf-8'))


def build():
    for lang in ('ru', 'en'):
        folder = ROOT / 'static' / ('en' if lang == 'en' else '')
        template = (folder / 'articles/history.html').read_text(encoding='utf-8')
        header = re.search(r'<header>.*?</header>', template, re.S)[0]
        footer = re.search(r'<footer>.*?</footer>', template, re.S)[0]
        ru = lang == 'ru'
        cards = []
        for index, item in enumerate(ITEMS):
            a, slug = item[lang], item['slug']
            toc = '<nav class="reading-toc" aria-label="'+('В этой статье' if ru else 'In this article')+'">'+''.join(f'<a href="#part-{i}">{escape(h)}</a>' for i,(h,_) in enumerate(a['sections']))+'</nav>'
            sections = ''.join(f'<section id="part-{i}"><h2>{escape(h)}</h2><p>{p}</p></section>' for i,(h,p) in enumerate(a['sections']))
            date = item.get('date')
            credit = (('Редакция Ask Horary · ' if ru else 'Ask Horary editorial team · ') + date) if date else ('Редакция Ask Horary · 26 ноября 2026' if ru else 'Ask Horary editorial team · November 26, 2026')
            back = 'Все статьи' if ru else 'All articles'
            body = f'<main class="reading-page"><a class="reading-back" href="/articles">← {back}</a><div class="reading-header"><span class="eyebrow">{escape(a["category"])}</span><h1>{escape(a["title"])}</h1><p class="lead">{escape(a["description"])}</p><p class="reading-credit">{credit}</p></div><div class="reading-layout">{toc}<article><p>{escape(a["intro"])}</p>{sections}<aside class="reading-takeaway"><p>{escape(a["takeaway"])}</p></aside><a class="reading-next" href="/"><strong>{escape(a["cta"])} ↗</strong></a><a class="reading-next" href="/articles/{a["related"]}"><span>{"Читать дальше" if ru else "Read next"}</span><strong>{escape(a["related_title"])} ↗</strong></a></article></div></main>'
            html = f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(a["title"])}</title><meta name="description" content="{escape(a["description"],quote=True)}"><link rel="icon" href="/static/icon.svg?v=2"><link rel="stylesheet" href="/static/style.css?v=11"></head><body>{header}{body}{footer}</body></html>'
            (folder / 'articles' / (slug+'.html')).write_text(html, encoding='utf-8')
            art = '<svg viewBox="0 0 220 220" aria-hidden="true" focusable="false"><g fill="none" stroke="currentColor" stroke-width="1.3"><circle cx="110" cy="110" r="86"/><circle cx="110" cy="110" r="50" stroke-dasharray="3 8"/><path d="M24 110H196M110 24V196"/><circle cx="150" cy="65" r="8"/></g></svg>'
            cards.append(f'<a class="journal-card tone-{index}" href="/articles/{slug}"><div class="journal-art">{art}<span>0{index+5}</span></div><div class="journal-card-copy"><div class="journal-meta">{escape(a["category"])}</div><h3>{escape(a["title"])}</h3><p>{escape(a["description"])}</p><span class="journal-read">{"Читать статью" if ru else "Read article"} ↗</span></div></a>')
        block = '<!-- search-articles:start -->'+''.join(cards)+'<!-- search-articles:end -->'
        for name in (('articles/index.html', 'index.html') if ru else ('articles/index.html',)):
            p = folder / name
            s = p.read_text(encoding='utf-8')
            s = re.sub(r'<!-- search-articles:start -->.*?<!-- search-articles:end -->', '', s, flags=re.S)
            assert '<div class="journal-grid">' in s
            s = s.replace('<div class="journal-grid">', '<div class="journal-grid">'+block, 1)
            p.write_text(s, encoding='utf-8')
    catalog_path = ROOT / 'static/locales/en.json'
    catalog = json.loads(catalog_path.read_text(encoding='utf-8'))
    catalog['Читать статью ↗'] = 'Read article ↗'
    for item in ITEMS:
        for field in ('title', 'description', 'category'):
            catalog[item['ru'][field]] = item['en'][field]
    catalog_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    build()
