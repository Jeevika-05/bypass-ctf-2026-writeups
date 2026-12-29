import json,random,hashlib,zlib
load=lambda f:json.load(open(f))[0]['json']
# ---- part 1: nonlinear parity (degree<=2 ANF per output bit, RANSAC over GF(2))
d=load('rec16_1.json')
def feat(x):
    b=[(x>>i)&1 for i in range(8)]
    v=[1]+b+[b[i]&b[j] for i in range(8) for j in range(i+1,8)]
    return sum(bit<<k for k,bit in enumerate(v))
NF=37
S=[(feat(x),y) for x,y in d['examples']]
def solve(rows):
    piv={}
    for f,y in rows:
        for p,(pf,py) in piv.items():
            if f>>p&1: f^=pf;y^=py
        if not f: continue
        p=f.bit_length()-1
        for q,(qf,qy) in list(piv.items()):
            if qf>>p&1: piv[q]=(qf^f,qy^y)
        piv[p]=(f,y)
        if len(piv)==NF: return sum(py<<p for p,(pf,py) in piv.items())
    return None
par=lambda v:bin(v).count('1')&1
rng=random.Random(16);coef=[]
for bit in range(8):
    data=[(f,(y>>bit)&1) for f,y in S];best=(-1,None)
    for _ in range(4000):
        c=solve(rng.sample(data,len(data)))
        if c is None: continue
        sc=sum(par(c&f)==y for f,y in data)
        if sc>best[0]: best=(sc,c)
    coef.append(best[1]);print('bit',bit,'agree',best[0],'/',len(data))
perm=[sum(par(coef[b]&feat(x))<<b for b in range(8)) for x in range(256)]
print('bijective',len(set(perm))==256)
inv={y:x for x,y in enumerate(perm)}
msg=bytes(inv[c] for c in d['ciphertext'])
print(msg,'crc ok',zlib.crc32(msg)==d['crc32'])
a1=msg.decode()+'|'+bytes(perm).hex()
# ---- part 2: serial operators (affine maps over F65537, consensus fit)
e=load('rec16_2.json');p=e['p'];F={}
for L in sorted(set(e['program'])):
    pts=[(x,y) for l,x,y in e['probes'] if l==L];best=(0,None)
    for i,(x1,y1) in enumerate(pts):
        for x2,y2 in pts[i+1:]:
            if x1==x2: continue
            a=(y1-y2)*pow(x1-x2,-1,p)%p;b=(y1-a*x1)%p
            sc=sum((a*x+b)%p==y for x,y in pts)
            if a and sc>best[0]: best=(sc,(a,b))
    F[L]=best[1];print(L,'agree',best[0],'/',len(pts))
v=e['terminal']
for L in reversed(e['program']):
    a,b=F[L];v=(v-b)*pow(a,-1,p)%p
a2=str(v)
print('a2',a2,'sha ok',hashlib.sha256(a2.encode()).hexdigest()==e.get('answer_sha256'))
open('ans/16.txt','w').write(a1+'\n'+a2)
