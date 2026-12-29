import json,itertools,hashlib,random,struct
# ---- part 2: predicate machine
d=json.loads(open('rec04_2.json','rb').read())[0]['json']
def step(r,m,a,b,c):
    if r[b]%m<r[c]%m: r[a]=(r[a]+r[b])&255
    else: r[a]^=r[c]
def inv(r,m,a,b,c):
    if r[b]%m<r[c]%m: r[a]=(r[a]-r[b])&255
    else: r[a]^=r[c]
ops=sorted({i[0] for p in d['probes'] for i in p[1]});sol=None
for perm in itertools.permutations([3,5,7,11]):
    mm=dict(zip(ops,perm));ok=True
    for init,ins,fin in d['probes']:
        r=list(init)
        for op,a,b,c in ins: step(r,mm[op],a,b,c)
        if r!=fin: ok=False;break
    if ok: sol=mm;break
print(sol)
r=list(d['terminal'])
for op,a,b,c in reversed(d['program']): inv(r,sol[op],a,b,c)
a2=bytes(r).hex();print(a2,hashlib.sha256(a2.encode()).hexdigest()==d['answer_sha256'])
# ---- part 1: parity-coupled permutation
e=json.loads(open('rec04_1.json','rb').read())[0]['json'];P=e['probes'];N=len(P)
bit=lambda v,i:(v>>i)&1
pi=None
for j in range(1,32):
    pass
cands={}
for j in range(1,32):
    res=[]
    for p in range(32):
        for q in range(32):
            if p==q: continue
            m=sum(bit(y,j)^bit(y,0)^bit(x,p)^bit(x,q) for x,y in P)
            if min(m,N-m)<=17: res.append((p,q,min(m,N-m)))
    cands[j]=res
common=set(range(32))
for j in range(1,32):
    pr=set()
    for p,qq,_ in cands[j]: pr|={p,qq}
    common&=pr
assert len(common)==1,common
q=next(iter(common));pi={0:q}
for j in range(1,32):
    pr=set()
    for p,qq,_ in cands[j]: pr|={p,qq}
    pr.discard(q);assert len(pr)==1,(j,pr);pi[j]=next(iter(pr))
assert sorted(pi.values())==list(range(32))
# mask & constants: s_ij = y_ij ^ x_i[pi(j)] = mask.x_i ^ c_j
def solve(rows,n):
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
    if len(piv)<n: return None
    return sum(piv[c][1]<<c for c in piv)
S=[[bit(y,j)^bit(x,pi[j]) for j in range(32)] for x,y in P]
random.seed(4)
while True:
    sub=random.sample(range(N),33)
    s=solve([(P[i][0]|(1<<32),S[i][0]) for i in sub],33)
    if s is None: continue
    mask=s&0xffffffff;c0=s>>32
    cs=[]
    for j in range(32):
        votes=sum(S[i][j]^(bin(mask&P[i][0]).count('1')&1) for i in range(N));cs.append(1 if votes>N/2 else 0)
    bad=sum(S[i][j]!=((bin(mask&P[i][0]).count('1')&1)^cs[j]) for i in range(N) for j in range(32))
    if bad<=17: break
print('mask',hex(mask),'bad',bad)
msg=b''
for y in e['target']:
    sols=[]
    for u in (0,1):
        x=0
        for j in range(32): x|=(bit(y,j)^u^cs[j])<<pi[j]
        if (bin(mask&x).count('1')&1)==u: sols.append(x)
    assert len(sols)==1,sols
    msg+=struct.pack('<I',sols[0])
a1=msg.decode();print(a1,hashlib.sha256(a1.encode()).hexdigest()==e['answer_sha256'])
open('ans/4.txt','w').write(a1+'\n'+a2)
