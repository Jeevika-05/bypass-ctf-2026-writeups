"""Find OpenStreetMap features with house number 44 within 45 m of a subway entrance in NYC."""
import json, urllib.request, urllib.parse

BBOX = '40.68,-74.03,40.78,-73.95'
q = (f'[out:json][timeout:90];node["railway"="subway_entrance"]({BBOX})->.s;'
     f'nwr["addr:housenumber"="44"](around.s:45)({BBOX});out center tags;')
req = urllib.request.Request('https://overpass-api.de/api/interpreter',
                             data=urllib.parse.urlencode({'data': q}).encode(),
                             headers={'User-Agent': 'ctf-osint-lookup/1.0'})
for e in json.load(urllib.request.urlopen(req, timeout=120))['elements']:
    t = e['tags']
    c = e.get('center', e)
    print(f"{c['lat']:.6f} {c['lon']:.6f} | 44 {t.get('addr:street')} | {t.get('name','')}")
