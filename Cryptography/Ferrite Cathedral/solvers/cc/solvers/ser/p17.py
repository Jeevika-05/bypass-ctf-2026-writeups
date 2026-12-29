import json,itertools
from fractions import Fraction as Fr
o=json.load(open('page17.json'))['evidence'];cp=o[0]['json'];sv=o[1]['json']
print(cp['scales'])
perms=[(p,sg) for p in itertools.permutations(range(2)) for sg in itertools.product((1,-1),repeat=2)]
def tf(T,v): s,(p,sg),t=T;return tuple(s*sg[i]*v[p[i]]+t[i] for i in range(2))
T={};bad=[]
for fr in sorted({t['frame'] for t in cp['ties']}):
    ts=[t for t in cp['ties'] if t['frame']==fr];best=None
    for s in cp['scales']:
        for pm in perms:
            for t0 in ts:
                p,sg=pm;t=tuple(t0['global'][i]-s*sg[i]*t0['local'][p[i]] for i in range(2))
                good=[x['id'] for x in ts if tf((s,pm,t),x['local'])==tuple(x['global'])]
                if best is None or len(good)>len(best[0]): best=(good,(s,pm,t))
    print(fr,len(ts),len(best[0]),best[1])
    assert len(best[0])==cp['valid_per_frame']
    T[fr]=best[1];bad+=[x['id'] for x in ts if x['id'] not in best[0]]
bad.sort()
st=[(s['id'],tf(T[s['frame']],s['local']),s['square_range']) for s in sv['stations']]
import sympy
found={}
for a,b,c in itertools.combinations(range(len(st)),3):
    (_,g0,r0),(_,g1,r1),(_,g2,r2)=st[a],st[b],st[c]
    A=sympy.Matrix([[2*(g1[j]-g0[j]) for j in range(2)],[2*(g2[j]-g0[j]) for j in range(2)]])
    if A.det()==0: continue
    rhs=sympy.Matrix([sum(x*x for x in g1)-sum(x*x for x in g0)-(r1-r0),sum(x*x for x in g2)-sum(x*x for x in g0)-(r2-r0)])
    B=A.LUsolve(rhs)
    if any(x.q!=1 for x in B): continue
    Bt=(int(B[0]),int(B[1]))
    if Bt in found or not all(abs(x)<=sv['limit'] for x in Bt): continue
    m=[s[0] for s in st if sum((s[1][j]-Bt[j])**2 for j in range(2))==s[2]]
    if len(m)>=8: found[Bt]=m
for k,v in found.items(): print(k,len(v))
tb=max(found,key=lambda k:len(found[k]));tm=set(found[tb]);assert len(tm)==sv['valid_ranges']
badr=sorted(s[0] for s in st if s[0] not in tm)
ans='%d,%d|%s|%s'%(*tb,','.join(bad),','.join(badr));print(ans);open('ans/17.txt','w').write(ans)
