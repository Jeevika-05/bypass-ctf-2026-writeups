from lib import *
from ortools.sat.python import cp_model
def poly():
    j=load(7,1,'foundry.json');H=set(map(tuple,j['holes']));B={(x,y) for x in range(j['width']) for y in range(j['height'])}-H
    m=cp_model.CpModel();cov=defaultdict(list);V={}
    for i,sh in j['pieces'].items():
        pl=set()
        for f in range(2):
            for r in range(4):
                s=[(-x if f else x,y) for x,y in sh]
                for _ in range(r):s=[(-y,x) for x,y in s]
                for dx in range(-9,19):
                    for dy in range(-9,19):
                        q=frozenset((x+dx,y+dy) for x,y in s)
                        if q<=B and tuple(j['anchors'][i]) in q:pl.add(q)
        for q in pl:
            v=V[i,q]=m.new_bool_var('')
            for c in q:cov[c].append(v)
        m.add_exactly_one(V[k] for k in V if k[0]==i)
    for c in B:m.add_exactly_one(cov[c])
    s=cp_model.CpSolver();s.parameters.num_workers=8;assert s.solve(m) in(2,4);sol=[k for k in V if s.value(V[k])]
    m.add(sum(V[k] for k in sol)<=len(sol)-1);print('second?',s.status_name(s.solve(m)))
    return '|'.join(i+':'+','.join('%d.%d'%c for c in sorted(q,key=lambda c:(c[1],c[0]))) for i,q in sorted(sol,key=lambda k:k[0]))
def frag():
    j=load(7,2);S={}
    for st,r,f in j['records']:
        for i,v in enumerate(f):
            g=(st+(i+r)%16)%101;assert S.setdefault(g,v)==v
    return chk(j,','.join(str(S[i]) for i in j['indices']))
save(7,[poly(),frag()])
