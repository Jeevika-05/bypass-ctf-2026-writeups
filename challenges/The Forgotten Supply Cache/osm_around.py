"""List named places near a point from OpenStreetMap. Usage: python osm_around.py LAT LON [radius_m]"""
import json, sys, urllib.request, urllib.parse

lat, lon = sys.argv[1], sys.argv[2]
r = sys.argv[3] if len(sys.argv) > 3 else '80'
q = (f'[out:json][timeout:90][date:"2021-06-01T00:00:00Z"];(nwr["name"](around:{r},{lat},{lon});'
     f'nwr["addr:housenumber"](around:{r},{lat},{lon});node["railway"="subway_entrance"](around:{r},{lat},{lon}););out center tags;')
req = urllib.request.Request('https://overpass-api.de/api/interpreter',
                             data=urllib.parse.urlencode({'data': q}).encode(),
                             headers={'User-Agent': 'ctf-osint-lookup/1.0'})
for e in json.load(urllib.request.urlopen(req, timeout=120))['elements']:
    t = e['tags']
    c = e.get('center', e)
    kind = next((f'{k}={t[k]}' for k in ('shop', 'amenity', 'railway', 'office', 'tourism', 'building', 'highway') if k in t), '')
    print(f"{c['lat']:.6f} {c['lon']:.6f} | {t.get('addr:housenumber','')} {t.get('addr:street','')} | {t.get('name','')} | {kind}")
