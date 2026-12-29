import json,itertools,hashlib
from collections import Counter
# ---- part 1: masked parity volume
d=json.loads(open('rec09_1.json','rb').read())[0]['json'];P=d['probes']
src={};mask={}
for k in range(7):
    best=None
    for i in range(7):
        c=Counter(ex[k]^orig[i] for orig,ex in P);m,cnt=c.most_common(1)[0]
        if best is None or cnt>best[0]: best=(cnt,i,m)
    print(k,best);src[k]=best[1];mask[k]=best[2]
assert sorted(src.values())==list(range(7))
out=b''
for row in d['target']:
    can=[None]*7
    for k in range(7):
        if row[k] is not None: can[src[k]]=row[k]^mask[k]
    miss=[i for i in range(7) if can[i] is None];assert len(miss)==1
    x=0
    for v in can:
        if v is not None: x^=v
    can[miss[0]]=x
    assert can[0]^can[1]^can[2]^can[3]^can[4]^can[5]^can[6]==0
    out+=bytes(can[:6])
a1=out.decode();print(a1,hashlib.sha256(a1.encode()).hexdigest()==d['answer_sha256'])
# ---- part 2: physical instruction bus
e=json.loads(open('rec09_2.json','rb').read())[0]['json']
src2={};mask2={}
for k in range(4):
    best=None
    for i in range(4):
        c=Counter(ph[k]^lg[i] for lg,ph in e['assembly']);m,cnt=c.most_common(1)[0]
        if best is None or cnt>best[0]: best=(cnt,i,m)
    print(k,best);src2[k]=best[1];mask2[k]=best[2]
assert sorted(src2.values())==list(range(4))
def logical(ph):
    l=[0]*4
    for k in range(4): l[src2[k]]=ph[k]^mask2[k]
    return l
ops=sorted({logical(i)[0] for t in e['traces'] for i in t[1]});print(ops)
def step(r,name,a,b,c):
    if name=='XOR3': r[a]^=r[b]^r[c]
    elif name=='ADDSUB': r[a]=(r[a]+r[b]-r[c])&255
    elif name=='ROT':
        k=r[b]&7;r[a]=((r[a]<<k)|(r[a]>>(8-k)))&255 if k else r[a]
    elif name=='SWAP': r[a],r[b]=r[b],r[a]
sol=None
for perm in itertools.permutations(['XOR3','ADDSUB','ROT','SWAP']):
    m=dict(zip(ops,perm));ok=True
    for init,ins,fin in e['traces']:
        r=list(init)
        for ph in ins:
            op,a,b,c=logical(ph);step(r,m[op],a,b,c)
        if r!=fin: ok=False;break
    if ok: sol=m;break
print(sol)
def inv(r,name,a,b,c):
    if name=='XOR3': r[a]^=r[b]^r[c]
    elif name=='ADDSUB': r[a]=(r[a]-r[b]+r[c])&255
    elif name=='ROT':
        k=r[b]&7;r[a]=((r[a]>>k)|(r[a]<<(8-k)))&255 if k else r[a]
    elif name=='SWAP': r[a],r[b]=r[b],r[a]
r=list(e['terminal'])
for ph in reversed(e['program']):
    op,a,b,c=logical(ph);inv(r,sol[op],a,b,c)
a2=bytes(r).hex();print(a2,hashlib.sha256(a2.encode()).hexdigest()==e['answer_sha256'])
open('ans/9.txt','w').write(a1+'\n'+a2)
