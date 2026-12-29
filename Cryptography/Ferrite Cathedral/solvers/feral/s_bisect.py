import itertools
def solve(d):
    n=d['vertices']; h=d['left_size']; E=d['edges']; Q=[(sum(1<<v for v in q['vertices']),q['left_count']) for q in d['quotas']]
    best=None
    for comb in itertools.combinations(range(1,n),h-1):
        m=1
        for v in comb: m|=1<<v
        if any(bin(m&qm).count('1')!=k for qm,k in Q): continue
        c=0
        for a,b,w in E:
            if ((m>>a)&1)!=((m>>b)&1): c+=w
        key=(c,[0]+list(comb))
        if best is None or key<best: best=key
    return '%d|%s'%(best[0],','.join(map(str,best[1])))
