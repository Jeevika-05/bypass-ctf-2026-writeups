import itertools
from collections import defaultdict
def solve(d):
    cls=defaultdict(list)
    for it in d['items']: cls[it['class']].append(it)
    cc=d['class_counts']; ks=sorted(cls)
    def combos(cs):
        res=[(0,0,())]
        for c in cs:
            new=[]
            opts=[(sum(i['mass'] for i in sub),sum(i['flux'] for i in sub),tuple(i['id'] for i in sub)) for sub in itertools.combinations(cls[c],cc[c])]
            for m,f,ids in res:
                for m2,f2,ids2 in opts: new.append((m+m2,f+f2,ids+ids2))
            res=new
        return res
    A=combos(ks[:2]); B=combos(ks[2:]); print(len(A),len(B))
    idx=defaultdict(list)
    for m,f,ids in B: idx[(m,f)].append(ids)
    sols=[]
    for m,f,ids in A:
        for ids2 in idx.get((d['total_mass']-m,d['total_flux']-f),[]): sols.append(sorted(ids+ids2))
    print('solutions',len(sols)); assert len(sols)==1
    return ','.join(sols[0])
