from lib import *
from ortools.graph.python import min_cost_flow
def powers():
    j=load(5,1);inv={c:b for a,b,c in j['probes']};return chk(j,','.join(str(inv[t]) for t in j['target']))
def relay():
    r=load(5,2,'reservoir.json');s=min_cost_flow.SimpleMinCostFlow()
    for e in r['edges']:s.add_arc_with_capacity_and_unit_cost(e[1],e[2],e[3],e[4])
    s.set_node_supply(0,r['demand']);s.set_node_supply(r['nodes']-1,-r['demand']);assert s.solve()==s.OPTIMAL
    return str(s.optimal_cost())+'|'+','.join('%s:%d'%(r['edges'][i][0],s.flow(i)) for i in sorted(range(len(r['edges'])),key=lambda i:r['edges'][i][0]) if s.flow(i))
if __name__=='__main__':save(5,[powers(),relay()])
