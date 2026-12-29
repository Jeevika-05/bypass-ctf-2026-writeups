from collections import defaultdict, Counter
def solve(d):
    m=defaultdict(list)
    for a,b,h in d['replicates']: m[tuple(sorted((a,b)))].append(h)
    D={k:sorted(v)[len(v)//2] for k,v in m.items()}
    print(' counts',Counter(len(v) for v in m.values()),'majority min',min(Counter(v).most_common(1)[0][1] for v in m.values()))
    clusters=[{x} for x in d['leaves']]; out=[]
    for h in sorted(set(D.values())):
        pairs=[k for k,v in D.items() if v==h]
        a,b=pairs[0]
        A=next(c for c in clusters if a in c); B=next(c for c in clusters if b in c)
        assert A is not B and len(pairs)==len(A)*len(B) and all(D[tuple(sorted((x,y)))]==h for x in A for y in B),h
        clusters=[c for c in clusters if c is not A and c is not B]+[A|B]
        out.append('%d:%s'%(h,','.join(sorted(A|B))))
    assert len(clusters)==1 and len(out)==len(d['leaves'])-1
    return ';'.join(out)
