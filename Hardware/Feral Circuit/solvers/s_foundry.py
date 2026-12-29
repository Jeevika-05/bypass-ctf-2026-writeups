import sys
sys.setrecursionlimit(10000)
def norm(cells):
    mr=min(r for r,c in cells); mc=min(c for r,c in cells); return tuple(sorted((r-mr,c-mc) for r,c in cells))
def orients(cells):
    res=set(); cur=list(cells)
    for _ in range(2):
        for _ in range(4):
            cur=[(c,-r) for r,c in cur]; res.add(norm(cur))
        cur=[(r,-c) for r,c in cur]
    return res
def solve(d):
    W=d['width'];H=d['height']; holes={tuple(h) for h in d['holes']}  # holes given as [x,y]? check both
    # holes/anchors are [x,y]? determine by trying (col,row) interpretation
    pcs=d['pieces']
    def run(order):
        # order: function mapping [a,b] -> (r,c)
        hl={order(h) for h in d['holes']}; anc={k:order(v) for k,v in d['anchors'].items()}
        free={(r,c) for r in range(H) for c in range(W)}-hl
        if sum(len(v) for v in pcs.values())!=len(free): return None
        pl={}
        for k,cells in pcs.items():
            L=[]
            for o in orients([order(x) for x in cells]):
                for r in range(H):
                    for c in range(W):
                        cs=[(r+a,c+b) for a,b in o]
                        if all(x in free for x in cs) and anc[k] in cs: L.append(frozenset(cs))
            pl[k]=list(set(L))
        sols=[]; used=set(); chosen={}
        def rec():
            if len(sols)>1: return
            if len(used)==len(free): sols.append(dict(chosen)); return
            cell=min(free-used)
            for k in pcs:
                if k in chosen: continue
                for p in pl[k]:
                    if cell in p and not (p&used):
                        chosen[k]=p; used.update(p); rec(); used.difference_update(p); del chosen[k]
        rec(); return sols
    for name,order in (('xy',lambda v:(v[1],v[0])),('rc',lambda v:(v[0],v[1]))):
        s=run(order)
        print(name,None if s is None else len(s))
        if s and len(s)==1:
            sol=s[0]
            # output as x.y with x=col,y=row for 'xy'
            parts=[]
            for k in sorted(sol):
                cells=sorted(sol[k])   # row then col
                parts.append(k+':'+','.join('%d.%d'%((c,r) if name=='xy' else (r,c)) for r,c in cells))
            return '|'.join(parts)
    raise Exception('none')
