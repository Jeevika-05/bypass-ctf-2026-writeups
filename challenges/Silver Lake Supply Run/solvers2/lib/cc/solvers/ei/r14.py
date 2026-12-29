import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
from lib import *
d,e=load(14); j=e['observations.json']; pr=j['probes']
rows=[x|1<<32 for x,y in pr]
fit=[gf2fit(rows,[y>>i&1 for x,y in pr],33) for i in range(32)]
print('errors',[f[0] for f in fit])
v=[f[1]&0xffffffff for f in fit]; c=[f[1]>>32 for f in fit]
for k in range(32):
    mask=v[0]^1<<k; u=[w^mask for w in v]
    if len(set(u))==32 and all(bin(w).count('1')==1 for w in u): break
else: raise SystemExit('no mask')
pi=[w.bit_length()-1 for w in u]
def enc(x): 
    par=bin(x&mask).count('1')&1
    return sum((((x>>pi[i])&1)^par^c[i])<<i for i in range(32))
def dec(y):
    for par in (0,1):
        x=sum(((y>>i&1)^par^c[i])<<pi[i] for i in range(32))
        if enc(x)==y: yield x
out=b''
for y in j['target']:
    s=list(dec(y)); assert len(s)==1,s; out+=s[0].to_bytes(4,'little')
ans=out.decode(); ok=hashlib.sha256(out).hexdigest()==j['answer_sha256']; print(ok)
if not ok: ans=ans.rstrip('\0'); assert hashlib.sha256(ans.encode()).hexdigest()==j['answer_sha256']
save(14,ans)
