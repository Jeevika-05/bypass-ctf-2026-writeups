import random
def solve(d):
    n=d['width']; tr=d['traces']; kmax=d['max_faults_per_output_bit']; random.seed(5)
    par=lambda v:bin(v).count('1')&1
    def gf2(rows):   # rows: (mask(n+1 bits incl const at bit n), rhs)
        piv={}
        for m,r in rows:
            for pc,(pm,pr) in piv.items():
                if (m>>pc)&1: m^=pm; r^=pr
            if m==0:
                if r: return None
                continue
            pc=m.bit_length()-1
            for k,(pm,pr) in list(piv.items()):
                if (pm>>pc)&1: piv[k]=(pm^m,pr^r)
            piv[pc]=(m,r)
        if len(piv)<n+1: return None
        return sum(piv[pc][1]<<pc for pc in piv)
    masks=[];consts=[]
    for j in range(n):
        eq=[(i|(1<<n),(o>>j)&1) for i,o in tr]; best=None
        for _ in range(20000):
            sol=gf2(random.sample(eq,n+1))
            if sol is None: continue
            bad=sum(par(m&sol)!=r for m,r in eq)
            if best is None or bad<best[0]: best=(bad,sol)
            if bad<=kmax: break
        assert best[0]<=kmax,(j,best[0])
        masks.append(best[1]&((1<<n)-1)); consts.append((best[1]>>n)&1)
    # invert: out = A in + c ; solve in for each capture by gaussian elimination on A
    out=[]
    for o in d['capture']:
        rows=[(masks[j]|(1<<n), ((o>>j)&1)^consts[j]) for j in range(n)]
        # solve for in (n unknowns): rows with mask only
        piv={}
        for m,r in [(masks[j],((o>>j)&1)^consts[j]) for j in range(n)]:
            for pc,(pm,pr) in piv.items():
                if (m>>pc)&1: m^=pm; r^=pr
            assert m
            pc=m.bit_length()-1
            for k,(pm,pr) in list(piv.items()):
                if (pm>>pc)&1: piv[k]=(pm^m,pr^r)
            piv[pc]=(m,r)
        assert len(piv)==n
        out.append(sum(piv[pc][1]<<pc for pc in piv))
    return ','.join('%05x'%v for v in out)
