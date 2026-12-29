import json,random
# ---- part 1: rational refraction
d=json.loads(open('rec11_1.json','rb').read())[0]['json'];p=d['prime'];R=d['rows'];nd=d['numerator_degree'];dd=d['denominator_degree']
def solve_lin(M,rhs):
    m=len(M);k=len(M[0]);A=[M[i][:]+[rhs[i]] for i in range(m)];r=0
    for c in range(k):
        pr=next((i for i in range(r,m) if A[i][c]%p),None)
        if pr is None: return None
        A[r],A[pr]=A[pr],A[r];iv=pow(A[r][c],-1,p);A[r]=[v*iv%p for v in A[r]]
        for i in range(m):
            if i!=r and A[i][c]:
                f=A[i][c];A[i]=[(a-f*b)%p for a,b in zip(A[i],A[r])]
        r+=1
    for i in range(r,m):
        if A[i][k]%p: return None
    return [A[i][k] for i in range(k)]
def ev(c,x):
    r=0
    for a in reversed(c): r=(r*x+a)%p
    return r
random.seed(1);K=nd+1+dd
while True:
    sub=random.sample(R,K)
    # unknown: p0..p_nd, q0..q_{dd-1};  sum p_i x^i - y sum q_i x^i = y x^dd
    M=[[pow(x,i,p) for i in range(nd+1)]+[(-y*pow(x,i,p))%p for i in range(dd)] for x,y in sub]
    rhs=[y*pow(x,dd,p)%p for x,y in sub]
    s=solve_lin(M,rhs)
    if s is None: continue
    num=s[:nd+1];den=s[nd+1:]+[1]
    if num[-1]==0: continue
    bad=[x for x,y in R if ev(den,x)==0 or ev(num,x)*pow(ev(den,x),-1,p)%p!=y]
    if len(bad)==d['faults']: break
a1='%s|%s|%s'%(','.join(map(str,num)),','.join(map(str,den)),','.join(map(str,sorted(bad))));print(a1)
# ---- part 2: frozen recurrence
e=json.loads(open('rec11_2.json','rb').read())[0]['json'];p=e['modulus'];T=e['traces'];n=e['order']
# first-post-seed equations: v[11] = sum_k c_k * v[11-k]  (k=1..11 newest first)
eqs=[([t[n-k] for k in range(1,n+1)],t[n]) for t in T]
random.seed(2)
while True:
    sub=random.sample(eqs,n)
    c=solve_lin([a for a,_ in sub],[b for _,b in sub])
    if c is None: continue
    ok=sum(sum(ci*ai for ci,ai in zip(c,a))%p==b for a,b in eqs)
    if ok>=len(T)-len(T)//7-12: break
print(ok,len(T),c)
# verify per-trace pattern: prefix valid up to altered idx
cnt=[]
for t in T:
    good=[sum(c[k-1]*t[n+j-k] for k in range(1,n+1))%p==t[n+j] for j in range(len(t)-n)]
    cnt.append(good)
import collections
print(collections.Counter(tuple(g) for g in cnt).most_common(4))
seed=list(e['terminal_seed']);seq=seed[:]
for _ in range(e['forecast_count']): seq.append(sum(c[k-1]*seq[-k] for k in range(1,n+1))%p)
a2=','.join(map(str,c))+'|'+','.join(map(str,seq[n:]));print(a2[:100])
open('ans/11.txt','w').write(a1+'\n'+a2)
