from lib import *
from ortools.sat.python import cp_model
def seat():
    j=load(44,1,'seating.json');N=j['names'];m=cp_model.CpModel();x={n:m.new_int_var(0,9,n) for n in N};m.add_all_different(x.values())
    for c in j['constraints']:
        a,b,v=x[c['a']],x[c['b']],c.get('value');d=m.new_int_var(0,9,'');m.add_abs_equality(d,a-b)
        k=c['kind']
        if k=='distance':m.add(d==v)
        elif k=='gap':m.add(d>=v)
        elif k=='parity':
            q=m.new_int_var(0,5,'');m.add(d==2*q+v)
        else:m.add(a<b)
    s=cp_model.CpSolver();assert s.solve(m) in(2,4);return ','.join(sorted(N,key=lambda n:s.value(x[n])))
def rig():
    j=load(44,2,'schedule.json');J=j['jobs'];C=sorted(j['crews'],key=lambda c:c['id']);idx={c['id']:i for i,c in enumerate(j['crews'])}
    G=lambda k:json.loads(j[k]) if isinstance(j[k],str) else j[k]
    it,tt,tf,fees,tc=G('initial_travel'),G('transfer_time'),G('transfer_fee'),G('fees'),int(j['travel_charge'])
    opts=[]
    for ci,c in enumerate(C):
        k=idx[c['id']];L=[]
        for a,b in itertools.permutations(range(len(J)),2):
            if fees[k][a] is None or fees[k][b] is None or tt[a][b] is None:continue
            A,B=J[a],J[b];s1=max(A['earliest'],c['ready']+it[k][a]);f1=s1+A['duration']
            if f1>A['latest_finish']:continue
            s2=max(B['earliest'],f1+tt[a][b]);f2=s2+B['duration']
            if f2>B['latest_finish']:continue
            use=[t for job,s,f in ((A,s1,f1),(B,s2,f2)) if job['equipment'] for t in range(s,f)]
            L.append(((A['id'],B['id']),a,b,fees[k][a]+fees[k][b]+tf[a][b]+it[k][a]*tc,use))
        opts.append(sorted(L))
    m=cp_model.CpModel();V=[[m.new_bool_var('') for _ in L] for L in opts];cov=defaultdict(list);tm=defaultdict(list)
    for L,v in zip(opts,V):
        m.add_exactly_one(v)
        for o,q in zip(L,v):
            cov[o[1]].append(q);cov[o[2]].append(q)
            for t in o[4]:tm[t].append(q)
    for i in range(len(J)):m.add_exactly_one(cov[i])
    for q in tm.values():m.add_at_most_one(q)
    cost=sum(o[3]*q for L,v in zip(opts,V) for o,q in zip(L,v))
    s=cp_model.CpSolver();s.parameters.num_workers=8
    m.minimize(cost);assert s.solve(m)==4;best=int(s.objective_value);m.add(cost==best)
    pick=[]
    for L,v in zip(opts,V):
        e=sum(i*q for i,q in enumerate(v));m.minimize(e);assert s.solve(m)==4;i=int(s.objective_value);m.add(v[i]==1);pick.append(L[i][0])
    return '|'.join('%s:%s>%s'%(c['id'],*p) for c,p in zip(C,pick))+'|%d'%best
save(44,[seat(),rig()])
