# usage: show.py N [maxchars]  -> decrypt page N (key=answers of page N-1 in work/pages/a{N-1}.txt; N=1 uses recovered dispatch)
# saves work/pages/pN.raw and work/pages/pN.json (list of records {record,name,specification,observations(parsed)})
import sys, os, json, csv, io
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cc_lib
csv.field_size_limit(10**9)
N = int(sys.argv[1])
maxc = int(sys.argv[2]) if len(sys.argv)>2 else 300
rows = cc_lib.load()
prev = cc_lib.initial(rows) if N==1 else open(f'work/pages/a{N-1}.txt').read()
blob = cc_lib.archives(rows)[N]
pt = cc_lib.decrypt(N, prev, blob)
open(f'work/pages/p{N}.raw','wb').write(pt)
try:
    recs = list(csv.DictReader(io.StringIO(pt.decode('utf-8'), newline='')))
    assert recs and 'record' in recs[0]
except Exception as e:
    print("NOT CSV:", repr(e), pt[:500]); sys.exit()
for r in recs:
    try: r['observations'] = json.loads(r['observations'])
    except Exception: pass
json.dump(recs, open(f'work/pages/p{N}.json','w'), indent=1)
def trunc(o):
    if isinstance(o,str): return o if len(o)<=maxc else o[:maxc]+f'...[{len(o)}]'
    if isinstance(o,list): return [trunc(x) for x in o[:12]]+(['...%d more'%(len(o)-12)] if len(o)>12 else [])
    if isinstance(o,dict): return {k:trunc(v) for k,v in o.items()}
    return o
for r in recs:
    print('=== record', r['record'], '|', r['name'])
    print(r['specification'])
    print('OBS:', json.dumps(trunc(r['observations']), ensure_ascii=False)[:3000])
