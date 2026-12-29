import json,random,hashlib,base64,itertools
from collections import Counter
load=lambda f:{o['name']:o.get('json',o) for o in json.load(open(f))}
# ---- part 1: field of mirrors
d=load('rec20_1.json');B=d['bench.json'];M=d['mirrors.json']
lo,hi=B['prime_interval'];T=B['register_tests']
primes=[n for n in range(lo,hi+1) if all(n%q for q in range(2,257))]
ok=[p for p in primes if sum((a*b+c)%p==r for a,b,c,r in T)==len(T)-B['register_faults']]
assert len(ok)==1,ok;p=ok[0]
C=B['tag_calibration'];aff=set()
for (x1,t1),(x2,t2) in itertools.combinations(C,2):
    if (x1-x2)%p:
        g=(t1-t2)*pow(x1-x2,-1,p)%p;b=(t1-g*x1)%p
        if g and sum((g*x+b)%p==t for x,t in C)==len(C)-B['tag_faults']: aff.add((g,b))
assert len(aff)==1,aff;gain,bias=aff.pop()
def interp(pts):
    n=len(pts);res=[0]*n
    for i,(xi,yi) in enumerate(pts):
        num=[1];den=1
        for j,(xj,_) in enumerate(pts):
            if j==i: continue
            num=[((num[k-1] if k>0 else 0)-xj*(num[k] if k<len(num) else 0))%p for k in range(len(num)+1)];den=den*(xi-xj)%p
        c=yi*pow(den,-1,p)%p
        for k in range(n): res[k]=(res[k]+c*num[k])%p
    return res
def ev(c,x):
    r=0
    for a in reversed(c): r=(r*x+a)%p
    return r
def sqrt(v):
    if v==0: return [0]
    if pow(v,(p-1)//2,p)!=1: return []
    q=p-1;s=0
    while q%2==0:q//=2;s+=1
    z=2
    while pow(z,(p-1)//2,p)!=p-1:z+=1
    m=s;c=pow(z,q,p);t=pow(v,q,p);r=pow(v,(q+1)//2,p)
    while t!=1:
        i=0;tt=t
        while tt!=1:tt=tt*tt%p;i+=1
        b=pow(c,1<<(m-i-1),p);m=i;c=b*b%p;t=t*c%p;r=r*b%p
    return [r,p-r]
deg=M['degree'];n=deg+1;inv=pow(gain,-1,p)
rows=[((r['tag']-bias)*inv%p,sum(r['pair'])%p,r['pair'][0]*r['pair'][1]%p) for r in M['rows']]
rng=random.Random(20);need=len(rows)-M['corrupted_pairs']
while True:
    sub=rng.sample(rows,n);h=interp([(x,s) for x,s,_ in sub]);good=[t for t in rows if ev(h,t[0])==t[1]]
    if len(good)>=need: break
bad=sorted(t[0] for t in rows if t not in good);print('prime',p,'gain',gain,'bias',bias,'bad',len(bad))
roots={}
for x,s,q in good:
    r=sqrt((s*s-4*q)%p);assert r;half=pow(2,-1,p)
    roots[x]=[(s+r[0])*half%p,(s-r[0])*half%p]
base=[t[0] for t in good[:n]];found=None
for mask in range(1<<deg):
    pts=[(base[0],roots[base[0]][0])]+[(base[i+1],roots[base[i+1]][(mask>>i)&1]) for i in range(deg)]
    f=interp(pts)
    if all(ev(f,x) in v for x,v in roots.items()): found=f;break
u,v=sorted([found,[(a-b)%p for a,b in zip(h,found)]])
assert u[-1] and v[-1] and u[-1]!=v[-1]
j=lambda l:','.join(map(str,l))
a1='%d,%d,%d|%s|%s|%s'%(p,gain,bias,j(u),j(v),j(bad));print(a1[:150])
# ---- part 2: packed oracle
e=load('rec20_2.json');fx=e['assembler-fixtures.json'];ct=e['compound-traces.json']
names=fx['fields'];order=[];masks=[]
for k in range(3):
    best=max(((c,n_,f,m) for f in range(3) for (m,n_) in Counter(bytes.fromhex(x['packed'])[k]^x['logical'][f] for x in fx['fixtures']).most_common(1) for c in [n_]))
    order.append(best[2]);masks.append(best[3]);print('byte',k,'field',names[best[2]],'mask',best[3],'agree',best[0])
assert sorted(order)==[0,1,2]
def unpack(h):
    b=bytes.fromhex(h) if isinstance(h,str) else h;out=[]
    for i in range(0,len(b),3):
        ins=[0,0,0]
        for k in range(3): ins[order[k]]=b[i+k]^masks[k]
        out.append(tuple(ins))
    return out
traces=[(list(bytes.fromhex(t['before'])),unpack(t['packed_stream']),list(bytes.fromhex(t['exported_after']))) for t in ct['traces']]
opcodes=sorted({i[0] for _,pr,_ in traces for i in pr});print('opcodes',opcodes)
rol=lambda x,s:((x<<s)|(x>>(8-s)))&255
def run(r,prog,m):
    r=r[:]
    for o,a,b in prog:
        k=m[o]
        if k=='XOR': r[a]^=b
        elif k=='ADD': r[a]=(r[a]+b)&255
        elif k=='ROL': r[a]=rol(r[a],b%8)
        elif k=='SWAP': r[a],r[b]=r[b],r[a]
        elif k=='MIX': r[a]=(r[a]+r[b])&255
        elif k=='MUL': r[a]=r[a]*(b|1)&255
        else: r[a]^=r[b]
    return r
NR=ct['registers'];sols=[]
# SWAP, MIX and XORMIX need b to be a register index
regops={o for o in opcodes if all(i[2]<NR for _,pr,_ in traces for i in pr if i[0]==o)}
for perm_ops in itertools.permutations(['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']):
    m=dict(zip(opcodes,perm_ops))
    if any(k in('SWAP','MIX','XORMIX') and o not in regops for o,k in m.items()): continue
    cols=[set(range(NR)) for _ in range(NR)]
    for before,prog,after in traces:
        r=run(before,prog,m)
        if sorted(r)!=sorted(after): break
        for s in range(NR): cols[s]&={i for i in range(NR) if r[i]==after[s]}
        if not all(cols): break
    else: sols.append((m,cols))
assert len(sols)==1,len(sols);m,cols=sols[0]
assert all(len(c)==1 for c in cols);exp=[min(c) for c in cols]
prog=unpack(base64.b64decode(e['program.bin']['base64']))
r=[0]*NR
for s,val in enumerate(bytes.fromhex(e['terminal.json']['exported'])): r[exp[s]]=val
for o,a,b in reversed(prog):
    k=m[o]
    if k=='XOR': r[a]^=b
    elif k=='ADD': r[a]=(r[a]-b)&255
    elif k=='ROL': r[a]=rol(r[a],(8-b%8)%8)
    elif k=='SWAP': r[a],r[b]=r[b],r[a]
    elif k=='MIX': assert a!=b;r[a]=(r[a]-r[b])&255
    elif k=='MUL': r[a]=r[a]*pow(b|1,-1,256)&255
    else: assert a!=b;r[a]^=r[b]
assert [run(r,prog,m)[i] for i in exp]==list(bytes.fromhex(e['terminal.json']['exported']))
a2='|'.join([bytes(r).hex(),j(order),j(masks),j(exp),','.join('%d:%s'%(o,m[o]) for o in opcodes)]);print(a2)
open('ans/20.txt','w').write(a1+'\n'+a2)
