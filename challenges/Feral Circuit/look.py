import sys, json, glob, subprocess
n=sys.argv[1]
subprocess.run([sys.executable,'-X','utf8','dump.py',n],check=True)
for f in sorted(glob.glob('work/rec%s/*.spec.txt'%n)): print('===',f); print(open(f,encoding='utf8').read())
for f in sorted(glob.glob('work/rec%s/**/*'%n,recursive=True))[:60]:
    if f.endswith('.json') and '.spec' not in f:
        d=json.load(open(f,encoding='utf8')); print('##',f)
        for k,v in (d.items() if isinstance(d,dict) else [('list',d)]): print(' ',k,type(v).__name__,len(v) if hasattr(v,'__len__') else '',json.dumps(v)[:300])
