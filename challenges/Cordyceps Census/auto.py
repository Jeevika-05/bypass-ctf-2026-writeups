# usage: auto.py N -> decrypt page N (if needed), run mapped solvers for each record, join answers, try to open page N+1
import sys, json, os, subprocess
N = int(sys.argv[1])
py = sys.executable
if not os.path.exists(f'work/pages/p{N}.json'):
    subprocess.run([py, '-I', 'show.py', str(N), '100'], stdout=subprocess.DEVNULL)
recs = json.load(open(f'work/pages/p{N}.json'))
mp = json.load(open('solvers/map.json'))
ok = True
for k, r in enumerate(recs):
    af = f'work/pages/a{N}_{k}.txt'
    if os.path.exists(af): continue
    s = mp.get(r['name'])
    if not s:
        print('UNMAPPED', k, r['name']); ok = False; continue
    out = subprocess.run([py, 'run_rec.py', str(N), str(k), s], capture_output=True, text=True).stdout
    print(f'--- rec {k} {r["name"]}:', out[-400:])
    if not os.path.exists(af): ok = False; print('NO ANSWER', k)
if ok:
    subprocess.run([py, 'page_answer.py', str(N)])
    r = subprocess.run([py, '-I', 'show.py', str(N+1), '100'], capture_output=True, text=True)
    print('NEXT PAGE', N+1, ':', r.stdout[:200].replace('\n', ' | '))
    subprocess.run([py, '-I', 'match.py', str(N+1)])
