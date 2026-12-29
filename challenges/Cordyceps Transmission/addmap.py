# usage: addmap.py N -> for each unmapped record of folio N, map by catalog spec-prefix match (path *.py) or by f_<name>.py guess in solvers/*/
import sys, json, glob, re, os
N = int(sys.argv[1]); recs = json.load(open(f'work/pages/p{N}.json'))
mp = json.load(open('solvers/map.json')); cat = open('solvers/catalog.txt').read().split('\n')
for k, r in enumerate(recs):
    if r['name'] in mp: continue
    key = r['specification'][:40]
    cands = []
    for l in cat:
        if key in l.replace("\\'", "'"):
            m = re.match(r"\S+ \d+ (\S+\.py) ::", l)
            if m: cands.append('solvers/' + m.group(1))
    slug = re.sub(r'[^a-z]', '', r['name'].lower())
    for f in glob.glob('solvers/**/f_*.py', recursive=True):
        b = re.sub(r'[^a-z]', '', os.path.basename(f)[2:-3])
        if b and (b in slug or slug.startswith(b)): cands.append(f)
    sys.path.insert(0,'solvers')
    from ff_reg import REG
    if not cands and r['name'] in REG: cands.append('solvers/ff_wrap.py:run')
    print(k, r['name'], '->', cands[:4])
    if cands:
        mp[r['name']] = cands[0]
json.dump(mp, open('solvers/map.json', 'w'), indent=1)
