"""Free calculators. Only return the calculations, never store birth details."""
from datetime import date, datetime, time, timezone, timedelta
from zoneinfo import ZoneInfo
from html import escape as e
from pathlib import Path
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict
from calculator import ChartInput, resolve
from editorial import OBSERVATORY
from events import position, delta, NAMES, SIGNS, swe
from sky import julian, utc, lunar_day
from engine import chart, wheel
from calculator_ui import COPY

TEXT = {l.split('|')[0]:l.split('|')[1:] for l in
        (Path(__file__).parent/'content/observatory.txt').read_text(encoding='utf8').splitlines()}
HOURS, ASC, MOON, DAILY, NATAL, PAIR = OBSERVATORY


class Inputs(BaseModel):
    model_config = ConfigDict(extra='forbid')
    first: ChartInput
    second: ChartInput | None = None
    day: date | None = None


def meta(lang, slug):
    t = TEXT[lang]
    title = t[1 + OBSERVATORY.index(slug)]
    return title, title + ' · ' + t[{HOURS:17, DAILY:18, PAIR:19}.get(slug,16)] + ' ' + COPY[lang]['free']


def form(lang, slug):
    t, c = TEXT[lang], COPY[lang]
    def panel(n):
        moment = '' if slug in (HOURS, DAILY) else f"""
        <label>{e(t[8])}<input name="moment" type="datetime-local" required min="1900-01-01T00:00" max="2100-12-31T23:59"></label>
        <select name="clock" aria-label="{e(c['local'])}"><option value="city">{e(c['local'])}</option><option value="utc">UTC</option></select>"""
        return f"""<fieldset><legend>{n}</legend><label>{e(t[7])}
        <input name="place" placeholder="{e(t[15])}" required autocomplete="off" maxlength="80"></label>
        <div class="matches" aria-live="polite"></div><small></small>{moment}</fieldset>"""
    day = '' if slug not in (HOURS, DAILY) else f"""<div class="date-step"><button type="button" data-shift="-1">−1</button>
        <input aria-label="{t[4]}" type="date" name="day" required min="1900-01-01" max="2100-12-31"><button type="button" data-shift="1">+1</button></div>"""
    return f"""<form id="astroForm" method="post" data-pick="{e(t[15])}" data-dst="{e(c['dst'])}" data-latitude="{e(c['latitude'])}" data-invalid_time="{e(c['invalid_time'])}">
        {day}<div class="astro-fields">{panel('A' if slug==PAIR else '✳')}{panel('B') if slug==PAIR else ''}</div>
        <button type="submit">{e(t[9])} ↗</button><button type="button" class="try-example">{e(t[24])}</button></form>
        <div id="astroOutput" aria-live="polite" tabindex="-1"></div>"""


def solar(day, city):
    zone = ZoneInfo(city['timezone'])
    coords = (float(city['longitude']),float(city['latitude']),0)
    midnight = datetime.combine(day,time(),zone)
    def event(start, kind):
        code, times = swe.rise_trans(start,swe.SUN,kind,coords,0,15,swe.FLG_MOSEPH)
        if code != 0:
            raise HTTPException(422,'sunrise')
        return times[0]
    rise = event(julian(midnight),swe.CALC_RISE)
    setting = event(rise,swe.CALC_SET)
    following = event(setting,swe.CALC_RISE)
    if utc(rise).astimezone(zone).date()!=day or not rise<setting<following or following-rise>1.2:
        raise HTTPException(422,'sunrise')
    return rise, setting, following


def calculate(tool, args, cities):
    from i18n import LANGUAGES, technical_text, localize_chart, localize_svg
    from sky_ui import LABELS
    lang = args.first.language
    if lang not in LANGUAGES or tool not in OBSERVATORY:
        raise HTTPException(404,'tool')
    t, labels = TEXT[lang], LABELS[lang]
    planets = [technical_text(n,lang) for n in NAMES]+labels[15:18]
    def zodiac(lon):
        m = int((lon%360)*60)
        return f'{technical_text(SIGNS[m//1800],lang)} {m//60%30}°{m%60:02}′'
    def location(item):
        city = cities.get(item.city_id)
        if not city:
            raise HTTPException(422,'invalid_city')
        if tool != MOON and abs(float(city['latitude']))>=66:
            raise HTTPException(422,'latitude')
        return city
    city = location(args.first)
    zone = ZoneInfo(city['timezone'])
    rows = []
    if tool in (HOURS, DAILY):
        day = args.day
        if not day or not 1900<=day.year<=2100:
            raise HTTPException(422,'invalid_time')
        rise, setting, following = solar(day,city)
        def stamp(j):
            d = utc(j).astimezone(zone)
            return d.strftime('%H:%M %Z') + (' +1' if d.date()>day else '')
        rows.extend([[t[10],stamp(rise)],[t[11],stamp(setting)]])
        if tool == HOURS:
            order = (6,5,4,0,3,2,1)
            offset = order.index((1,4,2,5,3,6,0)[day.weekday()])
            now = julian(datetime.now(timezone.utc))
            for i in range(24):
                a,b = (rise,setting) if i<12 else (setting,following)
                length = (b-a)/12
                start = a+(i%12)*length
                rows.append([f'{t[13+i//12]} {i%12+1:02} · {planets[order[(offset+i)%7]]}',stamp(start)+' – '+stamp(start+length),start<=now<start+length])
        else:
            noon = julian(datetime.combine(day,time(12),zone))
            moon = position(noon,1)[0]
            phase = (moon-position(noon,0)[0])%360
            rows.extend([[planets[1]+' · 12:00',zodiac(moon)],[t[12]+' · 12:00','🌑🌒🌓🌔🌕🌖🌗🌘'[int((phase+22.5)//45)%8]+f' {phase:.1f}°'],
                         ['℞ · 12:00',', '.join(planets[p] for p in range(2,10) if position(noon,p)[3]<0) or '0']])
            _,hits = lunar_day(day-timedelta(days=1))
            for j,p,angle in hits:
                if utc(j).astimezone(zone).date()==day:
                    rows.append([f'{planets[1]} {angle}° {planets[p]}',stamp(j)])
        return dict(title=f'{day} · {zone}',rows=rows)

    def birth(item):
        if not item or not item.moment:
            raise HTTPException(422,'invalid_time')
        loc = location(item)
        at = resolve(item,loc)
        return at,chart(at,float(loc['latitude']),float(loc['longitude']),'general')
    if tool==MOON:
        if not args.first.moment:
            raise HTTPException(422,'invalid_time')
        at = resolve(args.first,city)
        return dict(title=zodiac(position(julian(at),1)[0]), rows=[[planets[1],at.strftime('%Y-%m-%d %H:%M UTC')]])
    at,data = birth(args.first)
    asc = zodiac(swe.houses(julian(at),float(city['latitude']),float(city['longitude']),b'R')[1][0])
    if tool==ASC:
        return dict(title=asc,rows=[['ASC',at.strftime('%Y-%m-%d %H:%M UTC')]])
    if tool==PAIR:
        _,other = birth(args.second)
        for i,a in enumerate(data['planets']):
            for j,b in enumerate(other['planets']):
                distance = abs(delta(a['longitude'],b['longitude']))
                aspect = min((0,60,90,120,180),key=lambda x:abs(x-distance))
                if abs(aspect-distance)<=6:
                    rows.append([f'A · {planets[i]} ↔ B · {planets[j]}',f'{aspect}° (±{abs(aspect-distance):.1f}°)'])
        return dict(title=f'A ↔ B · {len(rows)} · ±6°',rows=rows)
    data = localize_chart(data,lang)
    rows = [[planets[i],zodiac(p['longitude'])] for i,p in enumerate(data['planets'])]
    return dict(title='ASC · '+asc,rows=rows,svg=localize_svg(wheel(data,city['name']).replace('ХОРАР · КАРТА МОМЕНТА',e(t[5])).replace('Хорарная карта с домами и таблицами положений',e(t[5])),lang))
