"""Geocentric tropical ephemeris. Instants are UTC Julian days internally."""
from datetime import datetime, timezone
from functools import lru_cache
from events import position, delta, root, crossing, TARGETS, swe

def utc(jd):
    return datetime.fromtimestamp(round((jd-2440587.5)*86400),timezone.utc)

def julian(dt):
    return dt.timestamp()/86400+2440587.5

@lru_cache(maxsize=64)
def lunar_day(day):
    """Find full Moon sign transits intersecting this UTC day and following days."""
    start=swe.julday(day.year,day.month,day.day,0)
    sign=int(position(start,1)[0]//30)
    def ingress(t,degree):
        return root(lambda x: delta(position(x,1)[0],degree),t,t+4)
    left=ingress(start-3,sign*30)
    periods=[]
    aspects=[]
    for i in range(5):
        s=(sign+i)%12
        right=ingress(left+0.01,((s+1)%12)*30)
        # The Moon outruns each of the six bodies throughout a sign.
        hits=[]
        for planet in (0,2,3,4,5,6):
            def phase(t):
                return position(t,1)[0]-position(t,planet)[0]
            a,b=phase(left),phase(right)
            for angle in TARGETS:
                if crossing(delta(a,angle),delta(b,angle)):
                    t=root(lambda x:delta(phase(x),angle),left,right)
                    if left<=t<right:
                        hits.append((t,planet,min(angle,360-angle)))
        aspects.extend(hits)
        periods.append((left,max(hits)[0] if hits else left,right,s))
        left=right
    return periods,sorted(aspects)

def retrogrades(year):
    """Build once offline. Include complete cycles that overlap this UTC year."""
    start,end=swe.julday(year,1,1,0),swe.julday(year+1,1,1,0)
    cycles=[]
    for p in range(2,10):
        t=start-200
        opened=None
        def speed(x):
            return position(x,p)[3]
        a=speed(t)
        while t<end+200:
            b=speed(t+4)
            if (a<0)!=(b<0):
                station=root(speed,t,t+4)
                if b<0:
                    opened=station
                elif opened is not None and station>start and opened<end:
                    cycles.append((opened,station,p))
                    opened=None
            a,t=b,t+4
    return sorted(cycles)

def planetary_hour(now,city):
    from zoneinfo import ZoneInfo
    coords=(float(city['longitude']),float(city['latitude']),0)
    jd=julian(now)
    # Use the weekday of local sunrise, including before midnight / dawn.
    def event(t,kind):
        result,times=swe.rise_trans(t,swe.SUN,kind,coords,0,15,swe.FLG_MOSEPH)
        if result!=0:
            raise ValueError('polar')
        return times[0]
    rise=event(jd-1.2,swe.CALC_RISE)
    following=event(rise+.01,swe.CALC_RISE)
    if following<=jd:
        rise,following=following,event(following+.01,swe.CALC_RISE)
    setting=event(rise,swe.CALC_SET)
    if not rise<=jd<following or not rise<setting<following or following-rise>1.2:
        raise ValueError('polar')
    start,end,offset=(rise,setting,0) if jd<setting else (setting,following,12)
    length=(end-start)/12
    n=int((jd-start)/length)
    weekday=utc(rise).astimezone(ZoneInfo(city['timezone'])).weekday()
    order=(6,5,4,0,3,2,1)
    ruler=order[(order.index((1,4,2,5,3,6,0)[weekday])+offset+n)%7]
    return ruler,utc(start+n*length),utc(start+(n+1)*length)

@lru_cache(maxsize=2)
def phases(year):
    def elongation(t):
        return position(t,1)[0]-position(t,0)[0]
    start=swe.julday(year,1,1,0)
    events=[]
    for k in range(int(swe.julday(year+1,1,1,0)-start)):
        t=start+k
        a,b=elongation(t),elongation(t+1)
        for index,target in enumerate((0,90,180,270)):
            if delta(a,target)<=0<delta(b,target) and crossing(delta(a,target),delta(b,target)):
                events.append((utc(root(lambda x:delta(elongation(x),target),t,t+1)),index))
    return events

@lru_cache(maxsize=16)
def mercury_turns(day):
    t=swe.julday(day.year,day.month,day.day,0)
    def speed(x):
        return position(x,2)[3]
    turns=[]
    for i in range(125):
        if (speed(t+i)<0)!=(speed(t+i+1)<0):
            turns.append(root(speed,t+i,t+i+1))
    return turns
