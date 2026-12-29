import json,itertools
from fractions import Fraction as Fr
from collections import Counter,defaultdict
o=json.load(open('page05.json'))['evidence'];bj=o[0]['json'];rj=o[1]['json']
import sympy
perms=[]
for p in itertools.permutations(range(3)):
    for sg in itertools.product((1,-1),repeat=3):
        perms.append((p,sg))
def R(pm,v): p,sg=pm; return tuple(sg[i]*v[p[i]] for i in range(3))
ratios=sorted({Fr(a,b) for a in (1,2,3) for b in (1,2,3)})
edges=defaultdict(list)
for t in rj['ties']: edges[(t['a'],t['b'])].append(t)
rel={}
for (a,b),ts in edges.items():
    best=None
    for pm in perms:
        for k in ratios:
            for t0 in ts:
                bv=R(pm,t0['b_local']);u=tuple(Fr(t0['a_local'][i])-k*bv[i] for i in range(3))
                good=[t['id'] for t in ts if all(Fr(t['a_local'][i])==k*R(pm,t['b_local'])[i]+u[i] for i in range(3))]
                if best is None or len(good)>len(best[0]): best=(good,pm,k,u)
    print(a,b,len(best[0]),best[1:3]);rel[(a,b)]=best
# global transforms: g(v)= k*R(v)+u  (frame local -> global). Represent as (k,pm,u)
def comp(T1,T2):  # apply T2 then T1: T1(T2(v))  with T=(k,pm,u)
    k1,p1,u1=T1;k2,p2,u2=T2
    # T1(k2 R2 v+u2)=k1 R1(k2 R2 v+u2)+u1 ; need composed signed perm: compute by basis
    cols=[R(p1,R(p2,e)) for e in [(1,0,0),(0,1,0),(0,0,1)]]
    # find pm matching: R(pm,e_j)=cols[j]
    for pm in perms:
        if all(R(pm,e)==c for e,c in zip([(1,0,0),(0,1,0),(0,0,1)],cols)): break
    else: raise
    uu=tuple(k1*sum(0 for _ in range(1))+u1[i] for i in range(3))
    r2=R(p1,u2); uu=tuple(k1*r2[i]+u1[i] for i in range(3))
    return (k1*k2,pm,uu)
ident=(Fr(1),((0,1,2),(1,1,1)),(Fr(0),)*3)
T={'F0':ident}
def edge_T(a,b): g,pm,k,u=rel[(a,b)];return (k,pm,u)  # maps b-local -> a-local
changed=True
while changed:
    changed=False
    for (a,b) in rel:
        if a in T and b not in T: T[b]=comp(T[a],edge_T(a,b));changed=True
print({k:(str(v[0]),v[1],tuple(map(str,v[2]))) for k,v in T.items()})
def Tapply(Tt,v):
    k,pm,u=Tt;r=R(pm,v);return tuple(k*r[i]+u[i] for i in range(3))
bad=[]
for t in rj['ties']:
    a,b=t['a'],t['b']
    if Tapply(T[a],t['a_local'])!=Tapply(T[b],t['b_local']): bad.append(t['id'])
print(len(bad),sorted(bad))
st=[]
for s in bj['stations']:
    g=Tapply(T[s['frame']],s['local']);assert all(x.denominator==1 for x in g)
    st.append((s['id'],g,s['squared_range']))
# beacon search
import numpy as np
lo,hi=bj['bounds'];found={}
for comb in itertools.combinations(range(len(st)),4):
    (i0,g0,r0),*rest=[st[i] for i in comb]
    A=[];B=[]
    for _,g,r in rest:
        A.append([2*(g[j]-g0[j]) for j in range(3)])
        B.append(sum(x*x for x in g0)-sum(x*x for x in g)+r-r0 if False else (sum(x*x for x in g)-sum(x*x for x in g0))-(r-r0))
    # |g-B|^2=r -> |g|^2-2g.B+|B|^2=r ; subtract g0 eq: |g|^2-|g0|^2-2(g-g0).B = r-r0 -> 2(g-g0).B = |g|^2-|g0|^2-(r-r0)
    M=sympy.Matrix(A)
    if M.det()==0: continue
    Bv=M.LUsolve(sympy.Matrix(B))
    if any(x.q!=1 for x in Bv): continue
    Bt=tuple(int(x) for x in Bv)
    if not all(lo<=x<=hi for x in Bt): continue
    m=[s[0] for s in st if sum((s[1][j]-Bt[j])**2 for j in range(3))==s[2]]
    if len(m)>=10: found[Bt]=m
for Bt,m in found.items(): print(Bt,len(m))
tb=max(found,key=lambda k:len(found[k]))
tm=set(found[tb]);fm=set(found[[k for k in found if k!=tb][0]])
badr=sorted(s[0] for s in st if s[0] not in tm)  # all non-genuine (false beacon + altered)
print(tb,len(tm),len(fm),badr)
ans='%d,%d,%d|%s|%s'%(*tb,','.join(sorted(bad)),','.join(badr));print(ans)
open('ans/5.txt','w').write(ans)
import sys
sys.exit()
for t in sorted(rj['ties'],key=lambda t:t['id'])[:26]:
    ga=Tapply(T[t['a']],t['a_local']);gb=Tapply(T[t['b']],t['b_local'])
    print(t['id'],[int(x) for x in ga],[int(x) for x in gb],'OK' if ga==gb else 'BAD')
print('hyp counts')
