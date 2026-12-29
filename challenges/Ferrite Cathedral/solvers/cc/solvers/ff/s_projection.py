import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
def solve(d):
    W,H,K=d['width'],d['height'],d['max_cell']+1; n=W*H; ms=d['measurements']; m=len(ms); f=d['faults']
    nv=n*K+m; A=[];lo=[];hi=[]
    def add(row,l,u): A.append(row);lo.append(l);hi.append(u)
    def cell(i,coef,row):
        for v in range(K): row[i*K+v]+=coef*v
    for i in range(n):
        row=np.zeros(nv); row[i*K:i*K+K]=1; add(row,1,1)
    for y in range(H):
        row=np.zeros(nv)
        for x in range(W): cell(y*W+x,1,row)
        add(row,d['row_totals'][y],d['row_totals'][y])
    for x in range(W):
        row=np.zeros(nv)
        for y in range(H): cell(y*W+x,1,row)
        add(row,d['column_totals'][x],d['column_totals'][x])
    for j,me in enumerate(ms):
        row=np.zeros(nv)
        for i,c in enumerate(me['mask']): cell(i,c,row)
        M=(K-1)*sum(map(abs,me['mask']))+abs(me['reading'])+1
        r1=row.copy(); r1[n*K+j]=-M; add(r1,-np.inf,me['reading'])
        r2=row.copy(); r2[n*K+j]=M; add(r2,me['reading'],np.inf)
    row=np.zeros(nv); row[n*K:]=1; add(row,0,f)
    def run():
        return milp(np.zeros(nv),constraints=LinearConstraint(np.array(A),lo,hi),integrality=np.ones(nv),bounds=Bounds(0,1),options={'time_limit':300})
    res=run(); assert res.x is not None,res.message
    x=np.rint(res.x); g=[int(x[i*K:i*K+K].argmax()) for i in range(n)]
    bad=sorted(me['id'] for me in ms if sum(c*v for c,v in zip(me['mask'],g))!=me['reading'])
    assert len(bad)==f,bad
    cut=np.zeros(nv)
    for i,v in enumerate(g): cut[i*K+v]=1
    add(cut,-np.inf,n-1); r2=run(); print(' second solution:',r2.x is not None,r2.message)
    assert r2.x is None
    return ''.join(map(str,g))+'|'+','.join(bad)
