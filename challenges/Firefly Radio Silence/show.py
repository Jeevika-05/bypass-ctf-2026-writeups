import sys, json, os, glob
sys.path.insert(0, '.'); import chain
n = int(sys.argv[1]); os.makedirs('work/rec', exist_ok=True)
if n == 1: prev = open('work/dispatch.txt').read()
else:
    parts_prev = sorted(glob.glob(f'work/rec/r{n-1}_*.json'), key=lambda p: int(p.split('_')[-1][:-5]))
    prev = '\n'.join(open(f'work/rec/a{n-1}_{k}.txt').read() for k in range(len(parts_prev)))
pt = chain.dec(n, prev.encode(), chain.recs[n - 1])
parts = chain.parse(pt); print(len(parts), [len(p) for p in parts])
for k, p in enumerate(parts): open(f'work/rec/r{n}_{k}.json', 'wb').write(p)
for k, p in enumerate(parts):
    d = json.loads(p); print('--- part', k, d['record']); print(d['specification'])
    for e in d['observations']:
        print('  ', e['name'], {kk: (vv if len(str(vv)) < 100 else str(vv)[:100] + '...') for kk, vv in (e['json'].items() if isinstance(e.get('json'), dict) else [('b64/list', str(e.get('json', e.get('base64', '')))[:80])])})
