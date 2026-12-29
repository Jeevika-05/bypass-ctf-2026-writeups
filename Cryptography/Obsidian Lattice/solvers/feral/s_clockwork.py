import itertools
from s_packed_oracle import sim_op, inv_op, NAMES
def solve(files):
    cal=files['calibration.json']; prog=files['program.json']; n=cal['registers']
    tr=[(list(bytes.fromhex(t['before'])),t['instructions'],list(bytes.fromhex(t['exported_after']))) for t in cal['compound_traces']]
    ops=sorted({i[0] for _,ins,_ in tr for i in ins}|{i[0] for i in prog['instructions']}); assert len(ops)==7,ops
    good=[]
    for order in itertools.permutations(NAMES):
        mp=dict(zip(ops,order)); ok=True; cand=[set(range(n)) for _ in range(n)]
        for before,ins,exp in tr:
            r=before[:]
            for o,a,b in ins: sim_op(r,mp[o],a,b)
            for j in range(n):
                cand[j]={i for i in cand[j] if r[i]==exp[j]}
                if not cand[j]: ok=False;break
            if not ok: break
        if ok: good.append((mp,cand))
    print('mappings',len(good)); mp,cand=good[0]; assert all(len(c)==1 for c in cand)
    ex=[next(iter(c)) for c in cand]; term=bytes.fromhex(prog['exported_terminal'])
    r=[0]*n
    for j in range(n): r[ex[j]]=term[j]
    for o,a,b in reversed(prog['instructions']): inv_op(r,mp[o],a,b)
    f=list(r)
    for o,a,b in prog['instructions']: sim_op(f,mp[o],a,b)
    assert bytes(f[ex[j]] for j in range(n))==term
    return '|'.join([bytes(r).hex(),','.join(map(str,ex)),','.join('%d:%s'%(k,mp[k]) for k in sorted(mp))])
