import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
from lib import *
from ortools.sat.python import cp_model
d,e=load(9); j=e['projection.json']; W,H,mx=j['width'],j['height'],j['max_cell']
def solve(forbid=None):
    m=cp_model.CpModel()
    x=[m.NewIntVar(0,mx,'x%d'%i) for i in range(W*H)]
    for r in range(H): m.Add(sum(x[r*W:(r+1)*W])==j['row_totals'][r])
    for c in range(W): m.Add(sum(x[c::W])==j['column_totals'][c])
    bad=[]
    for q in j['measurements']:
        b=m.NewBoolVar(q['id']); bad.append(b)
        ex=sum(k*v for k,v in zip(q['mask'],x))
        m.Add(ex==q['reading']).OnlyEnforceIf(b.Not()); m.Add(ex!=q['reading']).OnlyEnforceIf(b)
    m.Add(sum(bad)==j['faults'])
    if forbid:
        diff=[]
        for i,v in enumerate(forbid):
            b=m.NewBoolVar(''); m.Add(x[i]!=v).OnlyEnforceIf(b); diff.append(b)
        m.AddBoolOr(diff)
    s=cp_model.CpSolver(); s.parameters.num_workers=8; s.parameters.max_time_in_seconds=600
    st=s.Solve(m); print(s.StatusName(st),s.WallTime())
    if st in (cp_model.OPTIMAL,cp_model.FEASIBLE):
        return [s.Value(v) for v in x],[q['id'] for q,b in zip(j['measurements'],bad) if s.Value(b)]
x,ids=solve()
print('unique:',solve(x) is None)
save(9,''.join(map(str,x))+'|'+','.join(sorted(ids)))
