"""Interactive tropical wheel. Actual longitudes stay fixed when glyphs separate."""
from html import escape as e
from math import cos, sin, radians
from editorial import PLANETS
from events import NAMES, SIGNS, position
from guides import growth
from sky import julian, utc

GLYPHS = '☉☽☿♀♂♃♄♅♆♇'


def meta(lang, slug):
    copy = growth(lang)
    if slug in PLANETS:
        return copy['planets'][PLANETS.index(slug)]
    start = {'retrograde-planets-today':16, 'moon-phase-today':12}[slug]
    return copy['ui'][start:start+2]


def spaced(angles):
    order = sorted(range(len(angles)), key=angles.__getitem__)
    gaps = [(angles[p] - angles[order[j-1]]) % 360 for j,p in enumerate(order)]
    k = gaps.index(max(gaps))
    order = order[k:]+order[:k]
    base = angles[order[0]]
    points = [(angles[p]-base)%360 for p in order]
    # Pool adjacent labels into evenly spaced clusters with a common centre.
    groups = []
    for j, a in enumerate(points):
        groups.append([a-16*j, 1])
        while len(groups)>1 and groups[-2][0] > groups[-1][0]:
            b, n = groups.pop()
            c, m = groups.pop()
            groups.append([(b*n+c*m)/(n+m), n+m])
    offsets = [v for v,count in groups for _ in range(count)]
    return {p:base+offsets[j]+16*j for j,p in enumerate(order)}


def xy(angle, radius):
    return f'{200-radius*cos(radians(angle)):.2f} {200+radius*sin(radians(angle)):.2f}'


def wheel(angles, names, selected):
    labels = spaced(angles)
    svg = '<svg class="zodiac" viewBox="0 0 400 400">'
    for r in (196,155,78):
        svg += f'<circle cx="200" cy="200" r="{r}"/>'
    for j, symbol in enumerate('♈♉♊♋♌♍♎♏♐♑♒♓'):
        a = 30*j
        svg += f'<path d="M{xy(a,78)} L{xy(a,196)}"/><text transform="translate({xy(a+15,175)})">{symbol}︎</text>'
    for i, a in enumerate(angles):
        x,y = xy(a,153).split()
        svg += (f'<a href="#body-{i}" aria-label="{e(names[i])}" class="{"chosen" if i==selected else ""}">'
                f'<path d="M{x} {y} L{xy(labels[i],129)}"/><circle cx="{x}" cy="{y}" r="2"/>'
                f'<g transform="translate({xy(labels[i],113)})"><circle r="15"/><text>{GLYPHS[i]}︎</text></g></a>')
    return svg+'<text x="200" y="200">✳</text></svg>'


def controls(lang, now):
    u = list(map(e,growth(lang)['ui']))
    buttons = ''.join(f'<button type="button" data-day="{j-1}">{u[j]}</button>' for j in range(3))
    return f"""<form id="wheelForm" hidden data-invalid="{u[22]}">
    <div>{buttons}</div><div><label>{u[3]} · <span id="wheelZone">UTC</span>
    <input type="datetime-local" required id="wheelDate" min="1900-01-01T00:00" max="2100-12-31T23:59"
    value="{now:%Y-%m-%dT%H:%M}"></label><button type="submit">{u[5]}</button></div>
    <output role="status"></output></form>"""


def panel(lang, slug, moment):
    from i18n import technical_text
    from sky_ui import LABELS
    names = [technical_text(n,lang) for n in NAMES]+LABELS[lang][15:18]
    signs = [technical_text(n,lang) for n in SIGNS]
    jd = julian(moment)
    values = [position(jd,i) for i in range(10)]
    angles = [v[0] for v in values]
    u = list(map(e,growth(lang)['ui']))
    selected = PLANETS.index(slug) if slug in PLANETS else None

    def place(i):
        mins = int(angles[i]%30*60)
        return f'{e(names[i])} · {e(signs[int(angles[i]//30)])} {mins//60}°{mins%60:02}′'

    def motion(i):
        v = values[i][3]
        return f'{v:+.4f}° · '+('℞ '+u[6] if v<0 else u[7])

    if selected is not None:
        lead = f'<strong>{place(selected)}</strong><p>{u[23]} · {motion(selected)}</p>'
    elif slug == 'retrograde-planets-today':
        lead = '<strong>'+(' · '.join(e(names[i]) for i,v in enumerate(values) if v[3]<0) or u[26])+'</strong>'
    else:
        phase = (angles[1]-angles[0])%360
        fraction = (1-cos(radians(phase)))*50
        lead = f'<strong>{u[30+int((phase+22.5)//45)%8]} · ≈ {fraction:.1f}%</strong><p>{u[13]}</p>'
    trend = ''
    if selected is not None:
        trend = f'<h3>{e(names[selected])} · UTC</h3>'
        for offset in range(-3,4):
            lon, _, _, speed, *_ = position(jd+offset, selected)
            mins = int(lon%30*60)
            trend += (f'<div class="orbit-row{" active" if not offset else ""}">'
                      f'<strong>{utc(jd+offset):%Y-%m-%d %H:%M}</strong>'
                      f'<span>{e(signs[int(lon//30)])} {mins//60}°{mins%60:02}′</span>'
                      f'<span>{speed:+.4f}° {"℞" if speed<0 else ""}</span></div>')
    rows = ''
    for i, route in enumerate(PLANETS):
        text = e(growth(lang)['planets'][i][1])
        rows += f"""<div id="body-{i}" tabindex="-1"><a href="/{lang}/{route}">{GLYPHS[i]}︎ {place(i)} ↗</a>
        <small>{motion(i)}</small><p>{text}</p></div>"""
    return f"""<div class="wheelGrid"><div>{wheel(angles,names,selected)}</div>
    <div>{lead}<p>{u[8]}</p><a href="#positions">{u[25]} ↓</a></div></div>
    {trend}<h3 id="positions">{u[23]}</h3><div class="planetList">{rows}</div>"""
