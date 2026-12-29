import sys, json
sys.path.insert(0, sys.argv[2])
from parse import load
_, m, tail = load(sys.argv[1])
for mod in m['modules']:
    p = mod['programs']
    print(mod['module'], type(p).__name__, len(p), json.dumps(p)[:500])
for pg in m['notebook']['pages'][:2]:
    print(pg['number'], pg['sha256'], len(pg['body']))
