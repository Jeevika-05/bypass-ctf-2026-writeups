#!/usr/bin/env python3
# usage: run_rec.py N k solver_path   (solver from sibling-challenge families, see solvers/)
# page N, record k (row index within the page). Writes work/pages/rN_k.json; answer -> work/pages/aN_k.txt
import sys, os, json, subprocess, tempfile, shutil, re, glob
N, k = int(sys.argv[1]), int(sys.argv[2])
func = None
script = sys.argv[3]
if ':' in script: script, func = script.split(':', 1)
script = os.path.abspath(script)
timeout = int(sys.argv[4]) if len(sys.argv) > 4 else 280
here = os.path.dirname(os.path.abspath(__file__))
recs = json.load(open(f'{here}/work/pages/p{N}.json'))
rec = recs[k]
obs = rec['observations']
rj = {'record': rec['name'], 'specification': rec['specification'], 'observations': obs}
json.dump(rj, open(f'{here}/work/pages/r{N}_{k}.json', 'w'))
tmp = tempfile.mkdtemp(dir=os.environ.get('TMPDIR'))
b = os.path.basename(script)
dst = f'{here}/work/pages/a{N}_{k}.txt'
src = open(script).read()
if func:
    import importlib.util
    spec = importlib.util.spec_from_file_location('solmod', script); mod = importlib.util.module_from_spec(spec); sys.path.insert(0, os.path.dirname(script)); spec.loader.exec_module(mod)
    ans = getattr(mod, func)({'record': rec['name'], 'specification': rec['specification'], 'description': rec['specification'], 'observations': obs, 'evidence': obs})
    ans = ans if isinstance(ans, str) else str(ans)
    open(dst, 'w').write(ans); print('(func adapter)')
elif 'def solve(page' in src:
    import importlib.util
    spec = importlib.util.spec_from_file_location('solmod', script); mod = importlib.util.module_from_spec(spec); sys.path.insert(0, os.path.dirname(script)); spec.loader.exec_module(mod)
    ans = mod.solve({'description': rec['specification'], 'evidence': obs, 'note': ''})
    if not isinstance(ans, str): ans = ans.get('answer') if isinstance(ans, dict) else str(ans)
    open(dst, 'w').write(ans); print('(solve(page) adapter)')
elif b.startswith('f_'):
    r = subprocess.run([sys.executable, script, f'{here}/work/pages/r{N}_{k}.json', dst], cwd=tmp, capture_output=True, text=True, timeout=timeout)
    print(r.stdout[-3000:], r.stderr[-1500:])
else:
    m = re.search(r'(\d+)\.py$', b); K = int(m.group(1)) if m else 1
    os.makedirs(f'{tmp}/work/pages'); os.makedirs(f'{tmp}/ans')
    d = {'description': rec['specification'], 'evidence': obs, 'note': ''}
    for pth in (f'{tmp}/work/pages/p{K}.json', f'{tmp}/page{K:02d}.json', f'{tmp}/work/page{K:02d}.json', f'{tmp}/p{K}.json'):
        json.dump(d, open(pth, 'w'))
    r = subprocess.run([sys.executable, script], cwd=tmp, capture_output=True, text=True, timeout=timeout)
    print(r.stdout[-3000:], r.stderr[-1500:])
    cands = [f'{tmp}/work/pages/a{K}.txt', f'{tmp}/ans/{K}.txt', f'{tmp}/work/ans/{K}.txt', f'{tmp}/a{K}.txt', f'{tmp}/work/pages/a{K:02d}.txt']
    cands += [p for p in glob.glob(f'{tmp}/**/*.txt', recursive=True)]
    for c in cands:
        if os.path.exists(c):
            shutil.copy(c, dst); break
if os.path.exists(dst): print('ANSWER SAVED:', repr(open(dst).read()[:600]))
