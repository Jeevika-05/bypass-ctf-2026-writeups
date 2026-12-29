#!/usr/bin/env python3
"""run_old.py <record N> <old script> <old page K>: run a solver written for the
Quarantine Ward Six pages on a Firefly record (evidence=observations). Prints answer, saves work/rec/aN.txt"""
import sys, json, os, subprocess, tempfile, shutil
n, part, script, k = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], int(sys.argv[4])
rec = json.load(open(f'work/rec/r{n}_{part}.json'))
tmp = tempfile.mkdtemp(dir=os.environ.get('TMPDIR'))
os.makedirs(f'{tmp}/work/pages')
json.dump({'description': rec['specification'], 'evidence': rec['observations']}, open(f'{tmp}/work/pages/p{k}.json', 'w'))
r = subprocess.run([sys.executable, '-I', os.path.abspath(script)], cwd=tmp, capture_output=True, text=True, timeout=280)
print(r.stdout[-2500:], r.stderr[-1500:])
af = f'{tmp}/work/pages/a{k}.txt'
if os.path.exists(af):
    shutil.copy(af, f'work/rec/a{n}_{part}.txt'); print('ANSWER SAVED:', open(af).read())
