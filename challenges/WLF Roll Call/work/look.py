import csv, json, sys, collections
csv.field_size_limit(10**9)
rows = list(csv.DictReader(open(sys.argv[1], encoding='utf-8')))
print(len(rows), collections.Counter(r['type'] for r in rows))
seen = set()
for r in rows:
    try:
        d = json.loads(r['data'])
    except Exception:
        d = r['data']
    if r['type'] not in seen:
        seen.add(r['type'])
        print(r['type'], r['number'], r['data'][:600])
        print()
    if isinstance(d, dict) and r['type'] == 'district':
        print(r['number'], d.get('id'), d.get('district'), '|', d.get('specification','')[:100], '|', list(d.get('data',{}).keys()), len(r['data']))
    elif r['type'] != 'district':
        pass
for t in ('register',):
    for r in rows:
        if r['type'] == t: print(r['data'])
