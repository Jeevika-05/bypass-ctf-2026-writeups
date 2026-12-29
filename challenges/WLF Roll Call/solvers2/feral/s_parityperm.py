import hashlib
from collections import Counter
def solve(d):
    pr=d['probes']; n=32; T=len(pr)
    bit=lambda w,i:(w>>i)&1
    I=[[bit(a,i) for a,b in pr] for i in range(n)]; O=[[bit(b,i) for a,b in pr] for i in range(n)]
    best=None
    for k0 in range(n):
        Tv=[O[0][t]^I[k0][t] for t in range(T)]; perm=[k0]; sc=[1.0]; ok=True
        for j in range(1,n):
            cand=[]
            for k in range(n):
                z=sum(O[j][t]^I[k][t]^Tv[t] for t in range(T))/T; cand.append((max(z,1-z),k))
            cand.sort(reverse=True); perm.append(cand[0][1]); sc.append(cand[0][0])
        if len(set(perm))==n and (best is None or min(sc[1:])>best[0]): best=(min(sc[1:]),perm,k0)
    print('perm score',best[0],best[1]); perm=best[1]
    D=[[O[i][t]^I[perm[i]][t] for t in range(T)] for i in range(n)]
    c=[0]*n
    for i in range(n):
        z=Counter(D[0][t]^D[i][t] for t in range(T)); c[i]=z.most_common(1)[0][0]   # c_0^c_i  (relative to c_0=0)
    # P(in)^c0 per probe by majority over bits
    Pt=[Counter(D[i][t]^c[i] for i in range(n)).most_common(1)[0][0] for t in range(T)]
    # solve Pt = m.in ^ k  (k=c0 offset) by gaussian over GF(2), allow errors: use RANSAC-like via exact elimination on subsets
    import random
    random.seed(1); rows=[(pr[t][0]|(1<<32),Pt[t]) for t in range(T)]
    def solve_gf2(rs):
        piv={}
        for m,r in rs:
            for pc,(pm,prr) in piv.items():
                if (m>>pc)&1: m^=pm; r^=prr
            if m==0:
                if r: return None
                continue
            pc=m.bit_length()-1
            for k,(pm,prr) in list(piv.items()):
                if (pm>>pc)&1: piv[k]=(pm^m,prr^r)
            piv[pc]=(m,r)
        if len(piv)<33: return None
        return sum(((piv[pc][1])<<pc) for pc in piv)
    bestm=None
    for _ in range(3000):
        S=random.sample(rows,40); sol=solve_gf2(S)
        if sol is None: continue
        bad=sum(bin(m&sol).count('1')%2!=r for m,r in rows)
        if bestm is None or bad<bestm[0]: bestm=(bad,sol)
        if bad==0: break
    bad,sol=bestm; print('P fit mismatches',bad,'of',T)
    m=sol&0xffffffff; c0=(sol>>32)&1
    cc=[c0^c[i] for i in range(n)]
    out=b''
    for w in d['target']:
        o=[bit(w,i) for i in range(n)]
        res=None
        for p in (0,1):
            x=0
            for i in range(n): x|=(o[i]^p^cc[i])<<perm[i]
            if bin(x&m).count('1')%2==p^0: res=x if res is None else res
        # P(in)=m.in (with c0 folded: P_total = m.in ^ c0 ... recompute)
        cands=[]
        for p in (0,1):
            x=0
            for i in range(n): x|=(o[i]^p^c[i])<<perm[i]   # p here = P(in)^c0 ... handled below
            cands.append((p,x))
        sel=[x for p,x in cands if (bin(x&m).count('1')%2)^c0==p]
        assert len(sel)==1,len(sel)
        out+=sel[0].to_bytes(4,'little')
    print(out,hashlib.sha256(out).hexdigest()==d['answer_sha256'])
    return out.decode()
