"""Localized search pages and lessons. Only editorial copy, never visitor data."""
import calculator_ui
import json
import re
from functools import lru_cache
from html import escape as e
from pathlib import Path
from editorial import FIELD, FEATURES, REVISED, RELATIONS, TOOLS, LESSONS, TIME_PATH, TIME_LANGS, PRACTICE, extra_articles, LONDON

ROOT = Path(__file__).parent
# Lesson -> related interactive form. Five example groups use a common form.
RELATED = (2, 3, 4, 0, 1)


@lru_cache(maxsize=None)
def copy_for(lang):
    return json.loads((ROOT / 'content' / 'guides' / (lang + '.json')).read_text(encoding='utf-8-sig'))


@lru_cache(maxsize=2)
def time_copy(lang):
    return json.loads((ROOT / 'content' / 'guides' / (lang + '-time.json')).read_text(encoding='utf8'))


def time_guide(lang, data):
    copy = time_copy(lang)
    parts = []
    for paragraph in copy['paragraphs']:
        if paragraph.startswith('## '):
            parts.append('<h2>'+e(paragraph[3:])+'</h2>')
        else:
            parts.append('<p>'+e(paragraph)+'</p>')
    return f'''<main class="lesson"><article>
    <a href="/{lang}/articles">← {e(data['guides'])}</a>
    <h1>{e(copy['title'])}</h1><div class="lesson-grid"><div>
    {''.join(parts)}
    <a class="guide-action" href="/{lang}/horary-calculator#questionForm">{e(data['ask'])} ↗</a>
    <h2>{e(copy['sources'])}</h2>
    <ul><li><a href="https://aa.usno.navy.mil/faq/GAST">US Naval Observatory · Sidereal Time</a></li>
    <li><a href="https://www.astro.com/swisseph/swephprg.htm">Swiss Ephemeris · House calculation</a></li></ul>
    </div>{figure(lang,data)}</div>{links(lang,data)}</article></main>'''


SEARCH_COPY = json.loads((ROOT/'content/search_copy.json').read_text(encoding='utf8'))
MORE = {row.split('|')[0]: row.split('|')[1:] for row in
        (ROOT/'content/more-questions.txt').read_text(encoding='utf8').splitlines()}
PRACTICE_COPY = json.loads((ROOT/'content/practice.json').read_text(encoding='utf8'))


def practice_guide(lang, slug, data):
    copy = PRACTICE_COPY[lang][slug]
    destination = {
        'planetary-hours-example': 'planetary-hours#astroForm',
        'will-they-text-question': 'will-he-text-me#questionForm',
    }.get(slug, 'horary-calculator#chartForm')
    sections = []
    for heading, *paragraphs in copy['sections']:
        sections.append(f'<h2>{e(heading)}</h2>')
        sections.extend(f'<p>{e(p)}</p>' for p in paragraphs)
    return f'''<main class="lesson"><article>
    <a href="/{lang}/articles">← {e(data['guides'])}</a>
    <h1>{e(copy['title'])}</h1><p class="lesson-lead">{e(copy['lead'])}</p>
    <div class="lesson-grid"><div>{''.join(sections)}</div>
    <aside><h2>{e(data['next'])}</h2><p>{e(copy['note'])}</p>
    <a class="guide-action" href="/{lang}/{destination}">{e(copy['cta'])} ↗</a>
    </aside></div>{links(lang,data,exclude=slug)}</article></main>'''


def growth(lang):
    return GROWTH[lang]


GROWTH = {p.stem: json.loads(p.read_text(encoding='utf8')) for p in (ROOT/'content/growth').glob('*.json')}
LONDON_COPY = json.loads((ROOT / 'content/london.json').read_text(encoding='utf8'))


def london_article(lang, data):
    (title, lead, city, book, twins, hearing, inquiry, reply,
     horary, explanation, question, sources) = map(e, LONDON_COPY[lang])
    return f'''<main class="lesson london"><article>
    <a href="/{lang}/articles">← {e(data['guides'])}</a>
    <h1>{title}</h1><p class="lesson-lead">{lead}</p>
    <div class="london-layout">
    <section><h2>{city}</h2><p>{book}</p><p>{twins}</p></section>
    <div class="london-video"><!-- story-video --></div>
    <section><h2>{hearing}</h2><p>{inquiry}</p><p>{reply}</p>
    <h2>{horary}</h2><p>{explanation}</p><aside><p>{question}</p></aside>
    <a class="guide-action" href="/{lang}/articles/how-to-read-horary-chart">{e(data['read'])} →</a>
    <h2>{sources}</h2><ul>
    <li><a hreflang="en" href="https://www.londonmuseum.org.uk/collections/v/object-501732/monarchy-or-no-monarchy-in-england/">London Museum · Monarchy or No Monarchy (1651) ↗</a></li>
    <li><a hreflang="en" href="https://www.gutenberg.org/files/15835/15835-h/15835-h.htm">William Lilly’s History of His Life and Times, pp. 218–220 ↗</a></li>
    </ul></section></div></article></main>'''


def feature(lang, slug, data):
    title, lead, h2, first, h3, second, final = map(e, growth(lang)['articles'][slug])
    target = dict(zip(FEATURES, ('horary-calculator','void-of-course-moon','will-he-text-me','horary-calculator')))[slug]
    label = {'void-of-course-moon':growth(lang)['ui'][21], 'will-he-text-me':REL_COPY[lang][1][0]}.get(target, calculator_ui.COPY[lang]['title'])
    return f'''<main class="lesson"><article>
    <a href="/{lang}/articles">← {e(data['guides'])}</a><h1>{title}</h1>
    <p class="lesson-lead">{lead}</p><div class="lesson-grid"><div>
    <h2>{h2}</h2><p>{first}</p><h2>{h3}</h2><p>{second}</p><aside><p>{final}</p></aside>
    <a class="guide-action" href="/{lang}/{target}">{e(label)} →</a></div>{figure(lang,data)}
    </div></article></main>'''


def links(lang, data, tools=False, exclude=None):
    items = data['pages' if tools else 'articles']
    routes = TOOLS if tools else LESSONS
    prefix = '/' + lang + ('/' if tools else '/articles/')
    cards = ''.join(f'<a href="{prefix}{slug}"><span>{i+1:02}</span>{e(item[0])}<b aria-hidden="true">↗</b></a>'
                    for i, (slug, item) in enumerate(zip(routes, items)))
    if not tools and lang in TIME_LANGS:
        cards += f'<a href="/{lang}{TIME_PATH}"><span>06</span>{e(time_copy(lang)["title"])}<b aria-hidden="true">↗</b></a>'
    if not tools:
        for number, slug in enumerate(extra_articles(lang), 6):
            if slug in PRACTICE and slug != exclude:
                title = e(PRACTICE_COPY[lang][slug]['title'])
                cards += f'<a href="/{lang}/articles/{slug}"><span>{number:02}</span>{title}<b aria-hidden="true">↗</b></a>'
        for number, slug in enumerate(FEATURES, 6+len(extra_articles(lang))):
            title = e(growth(lang)['articles'][slug][0])
            cards += f'<a href="/{lang}/articles/{slug}"><span>{number:02}</span>{title}<b aria-hidden="true">↗</b></a>'
        number = 6 + len(extra_articles(lang)) + len(FEATURES)
        cards += f'<a href="{prefix}{LONDON}"><span>{number:02}</span>{e(LONDON_COPY[lang][0])}<b aria-hidden="true">↗</b></a>'
        for n, key in enumerate(FIELD, number + 1):
            if key != exclude:
                cards += f'<a href="{prefix}{key}"><span>{n:02}</span>{e(field_copy(lang)[key][0])}<b aria-hidden="true">↗</b></a>'
    if tools:
        cards = cards.replace(e(items[0][0]),e(calculator_ui.COPY[lang]['title']),1)
    title = data['topics' if tools else 'guides']
    return f'<section class="guide-links"><h2>{e(title)}</h2><div>{cards}</div></section>'


def figure(lang, data):
    url = f'/examples/{lang}/chart.svg'
    return (f'<figure class="guide-chart"><a href="{url}" target="_blank" rel="noopener">'
            f'<img src="{url}" alt="{e(data["labels"][1])}" width="1000" height="1200" loading="lazy"></a>'
            f'<figcaption>{e(data["chart"])}<br><a href="/{lang}/technical">{e(data["source"])} ↗</a></figcaption></figure>')


def lesson(lang, data, i):
    title, lead, first, body, second, detail, action = map(e, data['articles'][i])
    tool = RELATED[i]
    questions = ''
    if lang == 'ru' and i == 4:
        questions = '''<h3>Сверьте время и город на примере</h3>
        <p>Представьте, что в Москве вы отправили вопрос в 01:00 21 декабря. В карте указано 22:00 UTC 20 декабря. Это один момент. Вычтите три часа из московского времени и проверьте, не сменилась ли дата.</p>
        <p>Если вы спрашиваете о работе в другом городе, выберите тот город, где вы сейчас. При сравнении двух карт сверьте координаты, систему домов и градус ASC. Только после этого сравнивайте трактовки.</p>'''
    if lang == 'ru' and i == 3:
        questions = '''<h3>Как превратить тревогу в проверяемый вопрос</h3>
        <p>«Что у нас будет?» можно уточнить до «Договоримся ли мы о встрече до воскресенья?». Заранее решите, что считать договорённостью. Например, оба подтвердили время и место.</p>
        <p>Для работы принцип тот же. Вместо «Меня ценят?» спросите «Предложит ли руководитель новую должность на встрече в пятницу?». Отделите предложение от похвалы и запишите, что произошло после разговора.</p>'''
    if i == 3:
        for k, name in enumerate(data['groups']):
            rows = ''.join(f'<li><a href="/{lang}#sample-{j+1}">{e(data["questions"][j])} ↗</a></li>'
                           for j in range(5*k, 5*k+5))
            questions += f'<h3>{e(name)}</h3><ol start="{5*k+1}">{rows}</ol>'
    return f'''<main class="lesson"><article>
    <a href="/{lang}/articles">← {e(data['guides'])}</a>
    <h1>{title}</h1><p class="lesson-lead">{lead}</p>
    <div class="lesson-grid"><div><h2>{first}</h2><p>{body}</p>
    <h2>{second}</h2><p>{detail}</p>{questions}
    <aside><h2>{e(data['next'])}</h2><p>{action}</p></aside>
    <p class="lesson-note">{e(data['limit'])}</p>
    <a class="guide-action" href="/{lang}#questionForm">{e(data['ask'])} ↗</a>
    <p><a href="/{lang}/{TOOLS[tool]}">{e(data['pages'][tool][0])} →</a></p>
    </div>{figure(lang, data)}</div></article></main>'''


def relationship_copy():
    copy={}
    for line in (ROOT/'content/relationships.txt').read_text(encoding='utf8').splitlines():
        if line.startswith('['):
            rows=copy[line.strip('[]')]=[]
        elif line:
            rows.append(line.split('|'))
    return copy

REL_COPY=relationship_copy()
for code, items in GROWTH.items():
    SEARCH_COPY[code]['/planetary-positions'] = items['ui'][18:20]
    REL_COPY[code].extend(items['relations'])

def relation_links(lang,data,current):
    cards=''.join(f'<a href="/{lang}/{slug}"><span>{j+1:02}</span>{e(entry[0])}<b aria-hidden="true">↗</b></a>'
                  for j,(slug,entry) in enumerate(zip(RELATIONS,REL_COPY[lang])) if slug!=current)
    return f'<section class="guide-links relation-links"><h2>{e(data["pages"][2][0])}</h2><div>{cards}</div></section>'

def apply(html, lang, path):
    data = copy_for(lang)
    slug = path.split('/')[-1]
    title = description = None
    if slug in FIELD:
        title, description, *parts = field_copy(lang)[slug]
        main = field_page(lang, data, slug, title, description, parts)
        html = re.sub(r'<main\b.*?</main>', lambda _: main, html, count=1, flags=re.S)
    elif slug == LONDON:
        title, description = LONDON_COPY[lang][:2]
        html = re.sub(r'<main\b.*?</main>', lambda _: london_article(lang, data), html, count=1, flags=re.S)
    elif slug == 'history':
        link = f'<a class="reading-next" href="/{lang}/articles/{LONDON}">{e(LONDON_COPY[lang][0])} ↗</a>'
        return html.replace('</article>', link + '</article>', 1)
    elif slug in FEATURES:
        title, description = growth(lang)['articles'][slug][:2]
        html = re.sub(r'<main\b.*?</main>', lambda _: feature(lang,slug,data), html, count=1, flags=re.S)
    elif slug in PRACTICE:
        copy = PRACTICE_COPY[lang][slug]
        title, description = copy['title'], copy['description']
        html = re.sub(r'<main\b.*?</main>', lambda _: practice_guide(lang, slug, data), html, count=1, flags=re.S)
    elif path == TIME_PATH:
        copy = time_copy(lang)
        title, description = copy['title'], copy['description']
        html = re.sub(r'<main\b.*?</main>', lambda _: time_guide(lang,data), html, count=1, flags=re.S)
    elif slug in LESSONS:
        i = LESSONS.index(slug)
        title, description = data['articles'][i][:2]
        html = re.sub(r'<main\b.*?</main>', lambda _: lesson(lang, data, i), html, count=1, flags=re.S)
    elif not path or slug in TOOLS+RELATIONS:
        i = 2 if slug in RELATIONS else TOOLS.index(slug) if slug else None
        title, description = data['home'], data['description']
        sample, excerpt = data['intro'], data['excerpt']
        extra = ''
        if i is not None:
            title, description, sample, heading, explanation, excerpt = data['pages'][i]
            if slug in RELATIONS:
                title,description,sample=REL_COPY[lang][RELATIONS.index(slug)]
                heading=data['pages'][2][0]
                explanation, example = growth(lang)['cases'][RELATIONS.index(slug)]
                sample, example = example, sample
            if i == 0:
                labels = calculator_ui.COPY[lang]
                title, description = labels['title'], labels['intro']
                heading, explanation = labels['details'], labels['free']
            extra = f'<h2>{e(heading)}</h2><p>{e(explanation)}</p>'
        note = 'PNG · SVG · UTC' if i == 0 else data['free']
        action = calculator_ui.COPY[lang]['build'] if i == 0 else data['ask']
        hero = f'<h1>{e(title)}</h1><p class="lead">{e(description)}</p><p class="guide-free">{e(note)}</p>'
        html = re.sub(r'<h1>.*?<button id="demoBtn"', lambda _: hero+'<button id="demoBtn"', html, count=1, flags=re.S)
        jump = f'<a class="mobile-ask" href="#question">{e(action)} ↓</a>'
        html = html.replace('<button id="demoBtn"', jump+'<button id="demoBtn"', 1)
        picks = [sample] if i is not None else [data['pages'][j][2] for j in (2,3,0)]
        if slug in RELATIONS:
            picks.append(example)
            excerpt = data['pages'][2][4]
        choices = ''.join(f'<button type="button" class="guide-pick">{e(q)}</button>' for q in picks)
        html = html.replace('<details class="question-examples">', '<div class="guide-picks">'+choices+'</div><details class="question-examples">', 1)
        if i is None:
            heading, *more = MORE[lang]
            buttons = ''.join(f'<button type="button" class="extra-pick">{e(q)}</button>' for q in more)
            block = f'<details class="more-examples"><summary>{e(heading)}</summary><div>{buttons}</div></details>'
            html = html.replace('<details class="question-examples">',block+'<details class="question-examples">',1)
            html = html.replace('</main>', '<template id="sample-list">'+''.join(f'<span>{e(q)}</span>' for q in data['questions'])+'</template></main>', 1)
        html = html.replace('</head>', '<script src="/static/guides.js?v=2" defer></script></head>')
        faq = data.get('faq', {}).get(slug or 'home')
        help_section = ''
        if faq:
            entries = ''.join(f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q, a in faq[1:])
            help_section = f'<section class="guide-faq"><h2>{e(faq[0])}</h2>{entries}</section>'
        block = f'''<div class="guide-wrap"><section class="walkthrough">
        <div>{extra}<span class="eyebrow">{e(data['example'])}</span>
        <h2>{e(sample)}</h2><p>{e(excerpt)}</p><p class="lesson-note">{e(data['limit'])}</p>
        <a href="#questionForm">{e(action)} ↑</a></div>{figure(lang, data)}</section>
        {help_section}{links(lang,data,True)}{links(lang,data)}</div>'''
        if i in (None,2):
            block=block.replace('<div class="guide-wrap">','<div class="guide-wrap">'+relation_links(lang,data,slug),1)
        if slug in RELATIONS:
            block=block.replace('</section>',f'<a class="story-link" href="/{lang}/articles/will-my-ex-return">{e(data["articles"][0][0])} ↗</a></section>',1)
            title+=' · '+data['pages'][2][0]
        html = html.replace('<section class="how"', block+'<section class="how"', 1)
        if i == 0 or i is None:
            html = calculator_ui.render(html,lang,i == 0)
        if i == 0:
            html = html.replace('<section class="how"', '<section hidden class="how"',1)
    elif path == '/articles':
        html = html.replace('<div class="journal-grid">',links(lang,data)+links(lang,data,True)+'<div class="journal-grid">',1)
    elif slug in ('methods','how-to-read-horary-chart'):
        title = data['method' if slug=='methods' else 'read']
        html = re.sub(r'<h1>.*?</h1>', lambda _: '<h1>'+e(title)+'</h1>', html, count=1, flags=re.S)
        target = 'how-to-read-horary-chart' if slug=='methods' else LESSONS[4]
        label = data['read'] if slug=='methods' else data['articles'][4][0]
        html = html.replace('</main>',f'<p><a href="/{lang}/articles/{target}">{e(label)} →</a></p></main>',1)
    elif slug not in REVISED:
        return html
    if slug in REVISED:
        heading, *paras = map(e,growth(lang)['articles'][slug])
        target = dict(zip(REVISED, ('horary-calculator','lost-items','mercury-retrograde-today','technical')))[slug]
        content = '<section><h2>'+heading+'</h2>'+''.join(f'<p>{p}</p>' for p in paras)
        content += f'<a href="/{lang}/{target}">{e(growth(lang)["ui"][28])} ↗</a></section>'
        marker = '<a class="reading-next"' if '<a class="reading-next"' in html else '</article>'
        html = html.replace(marker,content+marker,1)
    if slug=='will-my-ex-return':
        html=html.replace('</main>',relation_links(lang,data,slug)+'</main>',1)
    if path in SEARCH_COPY[lang]:
        title, description = SEARCH_COPY[lang][path]
    if title:
        html = re.sub('<title>.*?</title>',lambda _: '<title>'+e(title)+'</title>', html, count=1)
    if description:
        html = re.sub('<meta name="description" content="[^"]*">',lambda _: '<meta name="description" content="'+e(description)+'">',html,count=1)
    return html.replace('</head>','<link rel="stylesheet" href="/static/guides.css"></head>')


@lru_cache(maxsize=16)
def field_copy(lang):
    rows = (ROOT / 'content' / 'fieldbook' / f'{lang}.txt').read_text(encoding='utf-8-sig').splitlines()
    return dict(zip(FIELD, (row.split('|') for row in rows), strict=True))


def field_page(lang, data, slug, title, description, parts):
    n = FIELD.index(slug)
    if slug == '50-horary-questions':
        sections = []
        for i in range(0, len(parts), 6):
            questions = ''.join(f'<li>{e(q)}</li>' for q in parts[i+1:i+6])
            sections.append(f'<section><h2>{e(parts[i])}</h2><ol start="{1+5*(i//6)}">{questions}</ol></section>')
        body = '<div class="field-list">' + ''.join(sections) + '</div>'
    else:
        body = ''.join(f'<section><h2>{e(h)}</h2><p>{e(p)}</p></section>'
                       for h, p in zip(parts[::2], parts[1::2], strict=True))
    notes = ''
    if n in (0, 1, 4, 9):
        # Swiss Ephemeris sample at 12:00 UTC. Values are absolute ecliptic longitudes.
        notes = """<figure><figcaption>London · 2027-01-15 · 12:00 UTC<br>51.5074° N · 0.1278° W</figcaption>
        <table><thead><tr><th>°</th><th>Regiomontanus</th><th>Placidus</th></tr></thead>
        <tbody><tr><th>☽</th><td>20.746°</td><td>20.746°</td></tr>
        <tr><th>ASC</th><td>51.237°</td><td>51.237°</td></tr>
        <tr><th>II</th><td>83.111°</td><td>76.990°</td></tr></tbody></table></figure>"""
    if n in (0, 1):
        notes += '<a href="https://horoscopes.astro-seek.com/horary-astrology-chart-calculator">Astro-Seek ↗</a>'
    if n == 2:
        notes += '<a href="https://www.nature.com/articles/318419a0">S. Carlson · Nature (1985) ↗</a>'
    if n in (4, 9):
        notes += '<a href="https://www.astro.com/swisseph/swisseph3.pdf">Swiss Ephemeris ↗</a>'
    related = ''.join(f'<a class="reading-next" href="/{lang}/articles/{FIELD[k]}">{e(field_copy(lang)[FIELD[k]][0])} →</a>'
                      for k in [(1,4),(0,9),(5,6),(8,5),(9,1),(3,7),(7,9),(6,2),(3,4),(4,0)][n])
    return f"""<main class="lesson fieldbook"><article><a href="/{lang}/articles">← {e(data['guides'])}</a>
      <h1>{e(title)}</h1><p class="lesson-lead">{e(description)}</p>
      <div class="lesson-grid"><div>{body}<a class="guide-action" href="/{lang}/horary-calculator">{e(calculator_ui.COPY[lang]['title'])} →</a></div>
      <aside>{notes}{related}</aside></div></article></main>"""
