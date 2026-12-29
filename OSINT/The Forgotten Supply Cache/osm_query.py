"""Query OpenStreetMap (Overpass) for Pret A Manger shops within 40 m of a subway entrance in NYC,
then list the named shops around each. Usage: python osm_query.py"""
import json, urllib.request, urllib.parse

URL = 'https://overpass-api.de/api/interpreter'
BBOX = '40.68,-74.03,40.78,-73.95'   # lower/mid Manhattan + downtown Brooklyn


def run(q):
    req = urllib.request.Request(URL, data=urllib.parse.urlencode({'data': q}).encode(),
                                 headers={'User-Agent': 'ctf-osint-lookup/1.0'})
    return json.load(urllib.request.urlopen(req, timeout=120))['elements']


def pos(e):
    c = e.get('center', e)
    return c['lat'], c['lon']


hits = run(f'[out:json][timeout:90][date:"2021-01-01T00:00:00Z"];node["railway"="subway_entrance"]({BBOX})->.s;'
           f'nwr["name"~"Pret",i](around.s:40)({BBOX});out center tags;')
for e in hits:
    t = e['tags']
    print(t.get('name'), '|', t.get('addr:housenumber'), t.get('addr:street'), '|', pos(e))
