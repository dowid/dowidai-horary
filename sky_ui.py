"""Server-rendered sky pages with optional local clock formatting."""
from datetime import datetime,timezone
from html import escape as e
from pathlib import Path
import json
import re
import calculator_ui
from guides import SEARCH_COPY, PRACTICE_COPY
from events import NAMES,SIGNS,position
from sky import julian,lunar_day,utc,phases,mercury_turns
from editorial import SKY, OBSERVATORY
import observatory
import daily
from editorial import DAILY
from guides import growth

ROOT=Path(__file__).parent/'content'
CYCLES=json.loads((ROOT/'retrogrades-2027.json').read_text())
LABELS={line.split('|')[0]:line.split('|')[1:] for line in (ROOT/'sky.txt').read_text(encoding='utf8').splitlines()}
EXTRA={line.split('|')[0]:line.split('|')[1:] for line in (ROOT/'celestial.txt').read_text(encoding='utf8').splitlines()}

def meta(lang,i):
    if i==0:
        return SEARCH_COPY[lang]['/planetary-positions']
    if SKY[i] in DAILY:
        return daily.meta(lang,SKY[i])
    if SKY[i] in OBSERVATORY:
        return observatory.meta(lang,SKY[i])
    if i<3:
        return LABELS[lang][i+1],LABELS[lang][i+4]
    return EXTRA[lang][0:2] if i==3 else EXTRA[lang][6:8]

GLYPHS='☉☽☿♀♂♃♄♅♆♇'

def stamp(t):
    if not isinstance(t,datetime):
        t=utc(t)
    return f'<time datetime="{t.isoformat()}">{t:%Y-%m-%d %H:%M}</time>'

def render(lang,slug='',day=None):
    from i18n import technical_text
    c=LABELS[lang]
    planets=[technical_text(n,lang) for n in NAMES]+c[15:18]
    signs=[technical_text(n,lang) for n in SIGNS]
    now=datetime.now(timezone.utc)
    jd=julian(now)
    periods,hits=lunar_day(day or now.date())
    left,start,end,s=next((r for r in periods if r[0]<=jd<r[2]),periods[0])
    def planet(i):
        return f'<span class="astro-icon" aria-hidden="true">{GLYPHS[i]}︎</span> {e(planets[i])}'
    def link(i):
        return f'<a href="/{lang}/{SKY[i]}">{e(meta(lang,i)[0])} ↗</a>'
    def row(a,b,d,active=False):
        return f'<div class="orbit-row{" active" if active else ""}"><strong>{a}</strong><span>{b}</span><span>{d}</span></div>'
    def head(a,b,d):
        return f'<div class="orbit-head">{row(a,b,d)}</div>'
    def aspects():
        items=[f'<li>{planet(1)} · {angle}° · {planet(p)} {stamp(t)}</li>' for t,p,angle in hits if t>=(periods[0][0] if day else jd)]
        return f'<h3>{c[7]}</h3><ul>{"".join(items[:3])}</ul>'
    clock=f'<div class="sky-clock">{stamp(now)} <button type="button" id="skyZone" data-local="{e(c[12])}">UTC</button></div>'
    tools = '<div class="astro-deck" id="freeTools"><h3>'+e(observatory.TEXT[lang][0])+'</h3><div>'+''.join(link(SKY.index(name)) for name in OBSERVATORY if name!=slug)+'</div></div>'
    u = list(map(e,growth(lang)['ui']))
    daily_links = ''.join(link(SKY.index(name)) for name in DAILY if name!=slug)
    tools += f'<details class="astro-deck"><summary>{u[27]}</summary><div>{daily_links}</div></details>'
    if not slug:
        rx=', '.join(planets[i] for i in range(2,10) if position(jd,i)[3]<0) or '0'
        form=f'<form id="hourForm"><label for="hourCity">{c[8]}</label><input id="hourCity" placeholder="{e(calculator_ui.COPY[lang]["city"])}" autocomplete="off" required minlength="2"><button aria-label="{e(c[8])}">→</button><div id="hourChoices"></div><output id="hourResult"></output></form>'
        return f"""<section class="sky sky-home" data-error="{c[14]}">
        <div class="sky-top"><h2>{c[0]}</h2>{clock}</div>
        <div class="sky-cards"><div><b>{planet(1)} · {signs[s]}</b><p>{c[19]} · {signs[(s+1)%12]}<br>{stamp(end)}</p>{link(0)}</div>
        <div><b>{c[2]}{" · "+c[11] if jd>=start else ""}</b><p>{stamp(start)}<br>→ {stamp(end)}</p>{link(1)}</div>
        <div><b>℞ · {c[11]}</b><p>{e(rx)}</p>{link(2)}</div></div>
        <div class="sky-links new-tools"><a href="/{lang}/moon-phase-today">{u[12]} ↗</a>{link(3)}{link(4)}
        <a href="/{lang}/retrograde-planets-today">{u[16]} ↗</a>
        <a href="/{lang}/synastry">{u[20]} ↗</a><a href="#questionForm">{u[11]} ↑</a></div>
        <div class="sky-lower"><div>{aspects()}</div>{form}</div>{tools}</section>"""
    i=SKY.index(slug)
    body=''
    if slug in OBSERVATORY:
        body=observatory.form(lang,slug)
        guide = PRACTICE_COPY.get(lang, {}).get('planetary-hours-example')
        if slug == observatory.HOURS and guide:
            body += f'<p><a href="/{lang}/articles/planetary-hours-example">{e(guide["title"])} ↗</a></p>'
    elif i==0 or slug in DAILY:
        body=daily.controls(lang,now)+'<div id="wheelPanel">'+daily.panel(lang,slug,now)+'</div>'
    elif i==1:
        body=f"""<form id="moonForm"><label for="moonDay">{c[13]} · UTC</label>
        <input type="date" id="moonDay" required min="1900-01-01" max="2100-12-31" value="{day or now.date()}"><button>{c[13]}</button></form>
        <p>☌ 0° · ⚹ 60° · □ 90° · △ 120° · ☍ 180°</p>"""
        body+=head(planets[1],c[9],c[10])
        for a,b,d,z in periods:
            active=b<=jd<d
            body+=row(signs[z]+' → '+signs[(z+1)%12]+(' · '+c[11] if active else ''),stamp(b),stamp(d),active)
    elif i==3:
        labels=EXTRA[lang]
        body='<div class="phase-filter" hidden><select id="phaseMonth" aria-label="'+e(labels[0])+'"><option value="0">2027</option></select>'
        body+='<select id="phaseType" aria-label="'+e(planets[1])+'"><option value="all">'+e(planets[1])+'</option>'
        body+=''.join(f'<option value="{j}">{e(name)}</option>' for j,name in enumerate(labels[2:6]))+'</select></div>'
        body+='<div class="phase-list">'
        for moment,index in phases(2027):
            sign=signs[int(position(julian(moment),1)[0]//30)]
            body+=f'<article data-phase="{index}"><span class="moon m{index}" aria-hidden="true"></span><div><strong>{e(labels[index+2])}</strong><small>{e(sign)}</small></div>{stamp(moment)}</article>'
        body+='</div>'
    elif i==4:
        labels=EXTRA[lang]
        retro=position(jd,2)[3]<0
        turn=next(t for t in mercury_turns(now.date()) if t>jd)
        body=f'<div class="mercury-now"><span aria-hidden="true">☿︎</span><div><strong>{labels[8+int(retro)]}</strong><p>{labels[10]} · {stamp(turn)}</p></div></div>'
        body+='<h3>'+u[24]+'</h3>'+head('℞',c[9],c[10])
        for b,d,p in CYCLES:
            if p==2: body+=row(planet(p),stamp(b),stamp(d),b<=jd<d)
    else:
        body+=head('℞',c[9],c[10])
        for b,d,p in CYCLES:
            body+=row(planet(p),stamp(b),stamp(d),b<=jd<d)
        body+=f'<p>{planet(3)} · 2027 · 0 ℞</p>'
    links=''.join(link(j) for j in range(len(SKY)) if j!=i and SKY[j] not in OBSERVATORY+DAILY)
    reading = {1:'void-of-course-moon-meaning', 4:'mercury-retrograde-explained'}.get(i)
    if reading:
        body += f'<p><a href="/{lang}/articles/{reading}">{e(growth(lang)["articles"][reading][0])} ↗</a></p>'
    calc=calculator_ui.COPY[lang]['title']
    return f"""<main class="sky sky-page" data-error="{c[14]}">
    <div class="sky-top"><a href="/{lang}">← {c[0]}</a>{clock}</div>
    <h1>{e(meta(lang,i)[0])}</h1><p>{e(meta(lang,i)[1])}</p><section id="skyData">{body}</section>
    <p class="sky-method"><a href="https://www.astro.com/swisseph/swephinfo_e.htm">Swiss Ephemeris</a> · Moshier · <a href="/{lang}/technical">Ask Horary ↗</a></p>
    <a class="sky-cta" href="/{lang}/horary-calculator">{e(calc)} →</a>{tools}<div class="sky-links">{links}</div></main>"""

def apply(html,lang,path):
    slug=path.strip('/')
    if slug in SKY:
        c=LABELS[lang]
        i=SKY.index(slug)
        html=re.sub('<title>.*?</title>',f'<title>{e(meta(lang,i)[0])}</title>',html,count=1)
        html=re.sub('<meta name="description" content="[^"]*">',f'<meta name="description" content="{e(meta(lang,i)[1])}">',html,count=1)
        html=re.sub(r'<main\b.*?</main>',lambda _:render(lang,slug),html,count=1,flags=re.S)
    elif not path:
        html=html.replace('<div class="guide-wrap">',render(lang)+'<div class="guide-wrap">',1)
    else:
        return html
    return html.replace('</head>','<link rel="stylesheet" href="/static/sky.css?v=5"><script src="/static/sky.js?v=5" defer></script></head>',1)
