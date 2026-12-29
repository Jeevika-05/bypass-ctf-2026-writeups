from lib import *
import zlib,glob
from ortools.sat.python import cp_model
def order():
    j=load(6,1,'chronology.json');m=cp_model.CpModel();x={e:m.new_int_var(0,23,e) for e in j['events']};m.add_all_different(x.values())
    for a,b in j['precedence']:m.add(x[a]<x[b])
    for g in j['groups']:
        M=sorted(g['members']);m.add(sum(x[e] for e in M)==g['slot_sum']);m.add(sum((i+1)*x[e] for i,e in enumerate(M))==g['weighted'])
    sols=[]
    class C(cp_model.CpSolverSolutionCallback):
        n=0
        def on_solution_callback(s):
            s.n+=1;o=','.join(sorted(x,key=lambda e:s.value(x[e])))
            if zlib.crc32(o.encode())==j['order_crc32']:sols.append(o)
    c=C();s=cp_model.CpSolver();s.parameters.enumerate_all_solutions=True;s.parameters.num_workers=1;s.parameters.max_time_in_seconds=50
    print(s.status_name(s.solve(m,c)),c.n,sols);assert len(sols)==1;return sols[0]
def mural():
    card=load(6,2,'mural-card.json');n=card['size'];T={}
    for f in glob.glob('work/rec/06/2/*.ppm'):
        d=open(f,'rb').read();T[os.path.basename(f)[:-4]]=np.frombuffer(d[-24*24*3:],np.uint8).reshape(24,24,3).astype(int)
    assert len(T)==n*n;E={};N=list(T)
    for t in N:
        a=T[t];E[t]=[a[0,1:-1],a[1:-1,-1],a[-1,1:-1][::-1],a[1:-1,0][::-1]]
    dark={(t,s):bool((E[t][s]<=6).all()) for t in N for s in range(4)};print('dark',sum(dark.values()))
    # after k clockwise turns final side s is original side (s-k)%4
    comp=defaultdict(set)
    K=[(t,s) for t in N for s in range(4) if not dark[t,s]]
    for t,s in K:
        for u,v in K:
            if t!=u and abs(E[t][s]-E[u][v][::-1]).sum()<=card['threshold']:comp[t,s].add((u,v))
    print('candidates',Counter(len(v) for v in comp.values()))
    m=cp_model.CpModel();P={}
    for r in range(n):
        for c in range(n):
            want=[r==0,c==n-1,r==n-1,c==0]
            for t in N:
                for k in range(4):
                    if [dark[t,(s-k)%4] for s in range(4)]==want and (t==card['anchor'])==((r,c)==(0,0)):P[r,c,t,k]=m.new_bool_var('')
    for r in range(n):
        for c in range(n):m.add_exactly_one(v for q,v in P.items() if q[:2]==(r,c))
    for t in N:m.add_exactly_one(v for q,v in P.items() if q[2]==t)
    by=defaultdict(list)
    for (r,c,t,k),v in P.items():by[r,c].append((t,k,v))
    for (r,c,t,k),v in P.items():
        for s,(dr,dc) in enumerate(((-1,0),(0,1),(1,0),(0,-1))):
            if (r+dr,c+dc) in by:
                m.add_bool_or([w for u,l,w in by[r+dr,c+dc] if (u,((s+2)%4-l)%4) in comp[t,(s-k)%4]]+[~v])
    s=cp_model.CpSolver();s.parameters.num_workers=12;s.parameters.max_time_in_seconds=50
    assert s.solve(m) in(2,4);sol=[q for q,v in sorted(P.items()) if s.value(v)]
    m.add(sum(P[q] for q in sol)<=n*n-1);print('second?',s.status_name(s.solve(m)))
    return ','.join('%s:%d'%(t,k) for r,c,t,k in sol)
if __name__=='__main__':save(6,[order(),mural()])
