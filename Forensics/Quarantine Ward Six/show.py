import sys, json
sys.path.insert(0, '.')
from notes_lib import *
n = int(sys.argv[1]); prev = open(f'work/pages/a{n-1}.txt').read()
sn = load(); t = decrypt(sn, n, prev)
open(f'work/pages/p{n}.json', 'w').write(t)
d = json.loads(t)
print(d.get('description')); 
for e in d.get('evidence', [])[:int(sys.argv[3]) if len(sys.argv)>3 else 8]:
    s = json.dumps({k: v for k, v in e.items()})
    print('--', e.get('name'), len(s)); print(s[:int(sys.argv[2]) if len(sys.argv) > 2 else 1500])
print({k: str(v)[:300] for k, v in d.items() if k not in ('description', 'evidence')})
