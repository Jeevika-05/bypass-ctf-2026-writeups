from lib import *
from ortools.sat.python import cp_model
def cages():
    j=load(36,1,'cages.json');m=cp_model.CpModel();x=[m.new_int_var(1,8,'') for _ in range(64)]
    for i in range(8):m.add_all_different(x[8*i:8*i+8]);m.add_all_different(x[i::8])
    for c in j['cages']:m.add(sum(x[i] for i in c['cells'])==c['sum'])
    for i,d in j['givens']:m.add(x[i]==d)
    s=cp_model.CpSolver();assert s.solve(m) in(2,4);return ''.join(str(s.value(v)) for v in x)
def spec():
    j=load(36,2,'spectrum-graph.json');C=j['costs'];n=len(C);adj=defaultdict(set)
    for a,b in j['edges']:adj[a].add(b);adj[b].add(a)
    rest=[0]*(n+1)
    for i in range(n-1,-1,-1):rest[i]=rest[i+1]+min(C[i])
    best=[10**9,None];a=[0]*n
    def dfs(i,c):
        if c+rest[i]>=best[0]:return
        if i==n:best[:]=[c,a[:]];return
        for k in range(4):
            if all(a[q]!=k for q in adj[i] if q<i):a[i]=k;dfs(i+1,c+C[i][k])
    dfs(0,0);return '%d|%s'%(best[0],''.join(map(str,best[1])))
save(36,[cages(),spec()])
