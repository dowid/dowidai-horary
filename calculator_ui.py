"""Render the calculator alongside the existing localized reading form."""
import json
import re
from html import escape
from pathlib import Path

COPY = json.loads((Path(__file__).parent/'content/calculator.json').read_text(encoding='utf8'))


def render(html, lang, calculator):
    c = {key:escape(value) for key,value in COPY[lang].items()}
    html = html.replace('</head>', '<link rel="stylesheet" href="/static/calculator.css"></head>', 1)
    if not calculator:
        link = f'<a class="calc-link" href="/{lang}/horary-calculator">{c["title"]} ↗</a>'
        return html.replace('<button id="demoBtn"', link+'<button id="demoBtn"', 1)
    start = html.index('<form id="questionForm">')
    end = html.index('</form>',start)+7
    form = html[start:end]
    city = form[form.index('<div class="city-wrap">'):form.index('<label class="consent">')]
    city = city[:city.index('</div></div>')+len('</div></div>')]
    question = form[:form.index('<label for="city">')] + form[form.index('<label class="consent">'):]
    question = re.sub(r'(<button type="submit" class="primary" id="submitBtn">).*?</button>',
                      lambda m:m[1]+c['ai']+' ↗</button>',question,count=1)
    form = f'''<form id="chartForm">
      <div class="form-top"><span class="eyebrow">Swiss Ephemeris</span><span class="free">Regiomontanus</span></div>
      <label for="city">{c['city']}</label>{city}
      <div class="calc-tabs">
        <label><input type="radio" name="mode" value="now" checked>{c['now']}</label>
        <label><input id="manualTime" type="radio" name="mode" value="custom">{c['custom']}</label>
      </div>
      <div id="chartFields" hidden>
        <select id="chartZone" aria-label="{c['local']}"><option value="city">{c['local']}</option><option value="utc">UTC</option></select>
        <input aria-label="{c['custom']}" id="chartTime" type="datetime-local" step="1" min="1900-01-01T00:00" max="2100-12-31T23:59:59">
      </div>
      <button type="submit" id="buildChart" class="primary">{c['build']} <span>↗</span></button>
      <p class="hint">{c['free']}</p><p id="chartError" role="alert" class="error" hidden></p>
    </form>'''
    html = html[:start]+form+html[end:]
    panel = f'''<div id="calcPanel" hidden data-labels="{escape(json.dumps(COPY[lang]),quote=True)}">
      <div id="calcOffer"><p>{c['hint']}</p><button id="openAI" type="button" class="primary">{c['ai']} ↗</button></div>
      <div id="aiSection" hidden>{question}</div>
    </div>'''
    html = html.replace('<div class="result-grid"><div>', '<div class="result-grid">'+panel+'<div id="interpretation">',1)
    html = html.replace('href="#questionForm"', 'href="#chartForm"').replace('href="#question"', 'href="#chartForm"')
    return html.replace('</head>', '<script src="/static/calculator.js?v=calc2" defer></script></head>',1)
