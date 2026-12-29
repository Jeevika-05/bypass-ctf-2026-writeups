import json,random,hashlib
from collections import Counter
load=lambda f:json.load(open(f))[0]['json']
# ---- part 1: extension field bus, y = A x + b over GF(2^8) mod 0x11B
def mul(a,b):
    r=0
    while b:
        if b&1: r^=a
        a<<=1
        if a&256: a^=0x11B
        b>>=1
    return r
M=[[mul(a,b) for b in range(256)] for a in range(256)]
INV=[0]+[M[a].index(1) for a in range(1,256)]
def solve(A):   # augmented square system, returns solution or None
    A=[r[:] for r in A];n=len(A)
    for c in range(n):
        p=next((r for r in range(c,n) if A[r][c]),None)
        if p is None: return None
        A[c],A[p]=A[p],A[c];iv=INV[A[c][c]];A[c]=[M[iv][v] for v in A[c]]
        for r in range(n):
            f=A[r][c]
            if r!=c and f: A[r]=[a^M[f][b] for a,b in zip(A[r],A[c])]
    return [A[i][n] for i in range(n)]
def apply(row,x):
    v=row[-1]
    for a,b in zip(row,x): v^=M[a][b]
    return v
d=load('rec17_1.json');P=d['probes'];rng=random.Random(17);rows=[]
for j in range(7):
    best=(-1,None)
    for _ in range(1500):
        s=rng.sample(P,8);c=solve([x+[1,y[j]] for x,y in s])
        if c is None: continue
        sc=sum(apply(c,x)==y[j] for x,y in P)
        if sc>best[0]: best=(sc,c)
    rows.append(best[1]);print('row',j,'agree',best[0],'/',len(P))
msg=[]
for y in d['target']:
    msg+=solve([rows[j][:7]+[y[j]^rows[j][7]] for j in range(7)])
a1=bytes(msg).rstrip(b'\0').decode();print(a1)
print('sha ok',hashlib.sha256(a1.encode()).hexdigest()==d['answer_sha256'])
# ---- part 2: phase mesh, iterative majority vote from the anchor
e=load('rec17_2.json');m=e['modulus'];an,av=e['anchor'];nodes=e['nodes'];R=e['readings']
adj={n:[] for n in nodes}
for r in R:
    adj[r['b']].append((r['a'],r['delta']));adj[r['a']].append((r['b'],-r['delta']))
ph={an:av}
for it in range(50):
    old=dict(ph)
    for n in nodes:
        if n==an: continue
        v=Counter((ph[o]+dl)%m for o,dl in adj[n] if o in ph)
        if v: ph[n]=v.most_common(1)[0][0]
    if ph==old: break
bad=sorted(r['id'] for r in R if (ph[r['b']]-ph[r['a']])%m!=r['delta'])
print('rounds',it,'bad',len(bad),'expected',e['faults'])
a2=','.join(str(ph[n]) for n in nodes)+'|'+','.join(bad)
if 'answer_sha256' in e: print('sha ok',hashlib.sha256(a2.encode()).hexdigest()==e['answer_sha256'])
open('ans/17.txt','w').write(a1+'\n'+a2)
