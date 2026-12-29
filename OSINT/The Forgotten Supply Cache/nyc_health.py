"""Match Pret A Manger addresses against restaurants numbered near 44 on the same street,
using NYC Open Data restaurant inspection results (dataset 43nn-pn8j). Usage: python nyc_health.py"""
import json, urllib.request, urllib.parse

URL = 'https://data.cityofnewyork.us/resource/43nn-pn8j.json?'


def query(**params):
    req = urllib.request.Request(URL + urllib.parse.urlencode(params), headers={'User-Agent': 'ctf-osint-lookup/1.0'})
    return json.load(urllib.request.urlopen(req, timeout=90))


sel = 'dba,building,street,boro'
prets = query(**{'$select': sel, '$where': "upper(dba) like 'PRET%'", '$group': sel, '$limit': 500})
print(len(prets), 'Pret records')
for p in sorted(prets, key=lambda r: (r.get('street', ''), r.get('building', ''))):
    print(' ', p.get('building'), p.get('street'), p.get('boro'))

r44 = query(**{'$select': sel, '$where': "building='44'", '$group': sel, '$limit': 2000})
streets = {(p.get('street'), p.get('boro')) for p in prets}
print('restaurants at number 44 on a street that has a Pret:')
for r in r44:
    if (r.get('street'), r.get('boro')) in streets:
        print(' ', r.get('dba'), '|', r.get('building'), r.get('street'), r.get('boro'))
