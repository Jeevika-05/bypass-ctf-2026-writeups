"""Every Pret A Manger mapped in Manhattan/Brooklyn on two past dates, with the distance to the
nearest subway entrance. Usage: python osm_allpret.py"""
import json, math, time, urllib.request, urllib.parse

BBOX = '40.68,-74.03,40.78,-73.95'


def run(q):
    req = urllib.request.Request('https://overpass-api.de/api/interpreter',
                                 data=urllib.parse.urlencode({'data': q}).encode(),
                                 headers={'User-Agent': 'ctf-osint-lookup/1.0'})
    return json.load(urllib.request.urlopen(req, timeout=120))['elements']


def metres(a, b):
    return math.hypot((a[0] - b[0]) * 111320, (a[1] - b[1]) * 84400)


seen = []
for date in ('2019-06-01T00:00:00Z', '2022-06-01T00:00:00Z'):
    els = run(f'[out:json][timeout:90][date:"{date}"];(nwr["name"~"^Pret",i]({BBOX});'
              f'node["railway"="subway_entrance"]({BBOX}););out center tags;')
    pts = lambda e: (e.get('center', e)['lat'], e.get('center', e)['lon'])
    subs = [pts(e) for e in els if e.get('tags', {}).get('railway') == 'subway_entrance']
    for e in els:
        t = e.get('tags', {})
        if t.get('railway') == 'subway_entrance' or 'Pret A' not in t.get('name', ''):
            continue
        p = pts(e)
        if any(metres(p, q) < 30 for q in seen):
            continue
        seen.append(p)
        print(f"{p[0]:.6f} {p[1]:.6f} | {t.get('addr:housenumber', '')} {t.get('addr:street', '')} | "
              f"subway {min(metres(p, s) for s in subs):.0f} m")
    time.sleep(8)
