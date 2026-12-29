import itertools
def solve(d):
    names=d['names']; idx={n:i for i,n in enumerate(names)}; n=len(names)
    cs=[(idx[c['a']],idx[c['b']],c['kind'],c['value']) for c in d['constraints']]
    def check(pos,mode):
        for a,b,k,v in cs:
            df=abs(pos[a]-pos[b])
            if k=='distance' and df!=v: return False
            if k=='before' and not pos[a]<pos[b]: return False
            if k=='parity' and df%2!=v: return False
            if k=='gap' and (df<v if mode=='ge' else df!=v): return False
        return True
    for mode in ('ge','eq'):
        sols=[p for p in itertools.permutations(range(n)) if check(p,mode)]
        print(mode,len(sols))
        if len(sols)==1:
            pos=sols[0]; order=sorted(range(n),key=lambda i:pos[i]); return ','.join(names[i] for i in order)
    raise Exception('no unique')
