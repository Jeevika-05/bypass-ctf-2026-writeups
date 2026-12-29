import sys,os,collections; sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
from lib import *
d,e=load(15); j=e['observations.json']; A=j['assembly']
order=[];mask=[]
for s in range(4):
    best=max((c,i,m) for i in range(4) for m,c in [collections.Counter(l[i]^p[s] for l,p in A).most_common(1)[0]])
    assert best[0]>=len(A)-7,best; order.append(best[1]); mask.append(best[2])
print(order,mask); assert sorted(order)==[0,1,2,3]
def un(p):
    x=[0]*4
    for s in range(4): x[order[s]]=p[s]^mask[s]
    return x
prog=[un(p) for p in j['program']]
tr=[(a,[un(p) for p in ins],b) for a,ins,b in j['traces']]
ops=sorted({i[0] for i in prog}); print(ops)
def run(r,n,a,b,c,inv=False):
    if n=='XOR':
        assert a not in (b,c) or b==c or not inv
        r[a]^=r[b]^r[c]
    elif n=='ADD':
        r[a]=(r[a]+(-1 if inv else 1)*(r[b]-r[c]))&255
    elif n=='ROL':
        s=r[b]&7
        if inv: s=(8-s)%8
        r[a]=((r[a]<<s)|(r[a]>>(8-s)))&255
    else: r[a],r[b]=r[b],r[a]
sols=[]
for p in itertools.permutations(['XOR','ADD','ROL','SWAP']):
    M=dict(zip(ops,p)); bad=0
    for a,ins,b in tr:
        r=list(a)
        for o,x,y,z in ins: run(r,M[o],x,y,z)
        bad+=r!=b
    sols.append((bad,p,M))
sols.sort(key=lambda s:s[0]); print([(s[0],s[1]) for s in sols[:3]])
M=sols[0][2]; r=list(j['terminal'])
amb=sum((M[o]=='XOR' and a in (b,c)) or (M[o]=='ADD' and a in (b,c)) or (M[o]=='ROL' and a==b) for o,a,b,c in prog); print('self-referencing',amb)
for o,a,b,c in reversed(prog): run(r,M[o],a,b,c,True)
ans=bytes(r).hex(); ok=hashlib.sha256(ans.encode()).hexdigest()==j['answer_sha256']; print(ok); assert ok
save(15,ans)
