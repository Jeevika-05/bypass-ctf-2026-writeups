import json,itertools,hashlib,random
# ---- part 1: halfword machine
d=json.loads(open('rec03_1.json','rb').read())[0]['json']
NAMES=['XOR','ADD','ROT','SWAP','MIX','MUL','ANDXOR'];M=0xffff
def rot(x,k): k%=16;return ((x<<k)|(x>>(16-k)))&M if k else x
def step(r,n,a,b):
    if n=='XOR': r[a]^=b
    elif n=='ADD': r[a]=(r[a]+b)&M
    elif n=='ROT': r[a]=rot(r[a],b)
    elif n=='SWAP': r[a],r[b]=r[b],r[a]
    elif n=='MIX': r[a]=(r[a]+r[b])&M
    elif n=='MUL': r[a]=(r[a]*(2*b+1))&M
    elif n=='ANDXOR': r[a]^=r[b]&0xfff0
ops=sorted({i[0] for p in d['probes'] for i in p[1]});print(ops)
sol=None
for perm in itertools.permutations(NAMES):
    m=dict(zip(ops,perm));ok=True
    for init,ins,fin in d['probes']:
        r=list(init)
        try:
            for op,a,b in ins: step(r,m[op],a,b)
        except IndexError: ok=False;break
        if r!=fin: ok=False;break
    if ok: sol=m;break
print(sol)
def inv(n,r,a,b):
    if n in('XOR','SWAP'): step(r,n,a,b)
    elif n=='ADD': r[a]=(r[a]-b)&M
    elif n=='ROT': r[a]=rot(r[a],(16-b%16)%16)
    elif n=='MIX': r[a]=(r[a]-r[b])&M
    elif n=='MUL': r[a]=(r[a]*pow(2*b+1,-1,65536))&M
    elif n=='ANDXOR': r[a]^=r[b]&0xfff0
r=list(d['terminal'])
for op,a,b in reversed(d['program']): inv(sol[op],r,a,b)
a1=','.join(map(str,r));print(a1,hashlib.sha256(a1.encode()).hexdigest()==d['answer_sha256'])
# ---- part 2: binary lattice
dd=json.loads(open('rec03_2.json','rb').read())[0]['json'];W=dd['width'];tr=dd['traces'];cap=dd['capture']
def solve_gf2(rows):  # rows: list of (mask(int over 21 bits incl const bit at 20), rhs) -> unknown vector or None
    piv={}
    for m,b in rows:
        for c,(pm,pb) in piv.items():
            if m>>c&1: m^=pm;b^=pb
        if m==0:
            if b: return None
            continue
        c=m.bit_length()-1
        for c2 in list(piv):
            if piv[c2][0]>>c&1: piv[c2]=(piv[c2][0]^m,piv[c2][1]^b)
        piv[c]=(m,b)
    if len(piv)<W+1: return None
    return sum(piv[c][1]<<c for c in piv)
random.seed(2);masks=[];consts=[]
for j in range(W):
    data=[((x|(1<<W)),(y>>j)&1) for x,y in tr]
    while True:
        s=solve_gf2(random.sample(data,W+1))
        if s is None: continue
        bad=sum((bin(s&m).count('1')&1)!=b for m,b in data)
        if bad<=dd['max_faults_per_output_bit']: break
    masks.append(s&((1<<W)-1));consts.append(s>>W&1);
print('bad per bit ok')
# invert: y = A x ^ c ; solve per capture via gaussian over rows
def apply(x): return sum(((bin(masks[j]&x).count('1')&1)^consts[j])<<j for j in range(W))
# build inverse by brute: solve A x = y^c
def invert(y):
    rows=[(masks[j]|(1<<W),((y>>j)&1)^consts[j]) for j in range(W)]
    # unknown x bits; treat rows as eq: sum masks[j]&x = rhs
    piv={}
    for m,b in [(masks[j],((y>>j)&1)^consts[j]) for j in range(W)]:
        for c,(pm,pb) in piv.items():
            if m>>c&1: m^=pm;b^=pb
        assert m,'singular'
        c=m.bit_length()-1
        for c2 in list(piv):
            if piv[c2][0]>>c&1: piv[c2]=(piv[c2][0]^m,piv[c2][1]^b)
        piv[c]=(m,b)
    return sum(piv[c][1]<<c for c in piv)
xs=[invert(y) for y in cap];assert all(apply(x)==y for x,y in zip(xs,cap))
a2=','.join('%05x'%x for x in xs);print(a2)
open('ans/3.txt','w').write(a1+'\n'+a2)
