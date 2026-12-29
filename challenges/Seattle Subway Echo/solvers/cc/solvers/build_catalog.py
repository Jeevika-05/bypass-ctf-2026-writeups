# builds catalog.txt: sibling puzzle description start -> solver script (best effort by number)
import json, glob, os, re
base = '/media/sf_Kali__shared/bypass-ctf/challenges'
out = []
def desc(d):
    if isinstance(d, dict):
        for k in ('description','specification'):
            if k in d: return d[k]
    return ''
for src, pat, solver_dir, fmt in [
    ('qw6', 'Quarantine Ward Six/work/pages/p*.json', 'qw6', 'p%02d.py'),
    ('vc', 'The Vaccine Courier/work/pages/p*.json', 'vc', 'p%02d.py'),
    ('ser', 'Seraphite Headcount/work/page*.json', 'ser', 'p%02d.py'),
    ('fit', 'Firefly Infected Trials/work/pages/p*.json', 'fit', 'p%02d.py')]:
    for f in sorted(glob.glob(f'{base}/{pat}')):
        m = re.search(r'(\d+)\.json$', f)
        if not m: continue
        n = int(m.group(1))
        try: d = json.load(open(f))
        except Exception: continue
        s = desc(d) or json.dumps(d)[:200]
        out.append(f"{src} {n:02d} {solver_dir}/{fmt % n} :: {s[:140]!r}")
for f in sorted(glob.glob(f'{base}/Firefly Radio Silence/work/rec/r*_*.json')):
    d = json.load(open(f)); out.append(f"frs {os.path.basename(f)} :: {d.get('record')} :: {d['specification'][:110]!r}")
open('/media/sf_Kali__shared/bypass-ctf/challenges/Cordyceps Census/solvers/catalog.txt','w').write('\n'.join(out))
print(len(out))
