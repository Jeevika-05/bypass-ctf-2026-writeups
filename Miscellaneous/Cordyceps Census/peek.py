# usage: peek.py N [k] [maxchars] -> print spec + observations (truncated) of record k (all if omitted) on page N
import sys, json
N = int(sys.argv[1]); only = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2] != '-' else None
mx = int(sys.argv[3]) if len(sys.argv) > 3 else 1200
for k, r in enumerate(json.load(open(f'work/pages/p{N}.json'))):
    if only is not None and k != only: continue
    print('==', k, r['name']); print(r['specification'])
    for e in r['observations']:
        print('--', e['name'], json.dumps(e.get('json', e.get('base64', '')))[:mx])
