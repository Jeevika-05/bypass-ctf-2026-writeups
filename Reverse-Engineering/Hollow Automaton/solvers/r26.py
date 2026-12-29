from lib import *
from sympy.ntheory.modular import crt
def aff():
    j=load(26,1);p=j['p'];P=j['probes']
    A=[x+[1] for x,y in P];W=[ransac(A,[y[i] for x,y in P],p,len(P)-5) for i in range(6)]
    M=[[int(v) for v in w[:6]] for w in W];c=[int(w[6]) for w in W]
    out=b''.join(bytes(solve_mod(M,[(t[i]-c[i])%p for i in range(6)],p)[:,0].tolist()) for t in j['target'])
    return chk(j,out.rstrip(b'\0').decode())
def cong():
    j=load(26,2);S=[];ps=[]
    for t in j['tables']:
        R=t['rows'];p=t['p']
        x=ransac([r[:5] for r in R],[r[5] for r in R],p,len(R)-3);S.append([int(v) for v in x]);ps.append(p)
    return chk(j,','.join(str(int(crt(ps,[s[i] for s in S])[0])) for i in range(5)))
save(26,[aff(),cong()])
