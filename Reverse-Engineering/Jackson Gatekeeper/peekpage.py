import sys,json
d=json.load(open('work/page%02d.txt'%int(sys.argv[1])))
print(d.keys()); print(d['description'])
for e in d['evidence']:
    j=e.get('json')
    print('==',e['name'], list(e.keys()))
    if isinstance(j,dict):
        for k,v in j.items():
            s=json.dumps(v); print('  ',k,len(v) if hasattr(v,'__len__') else '', s[:int(sys.argv[2]) if len(sys.argv)>2 else 600])
    else:
        print(json.dumps(j if j is not None else e)[:900])
