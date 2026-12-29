import random
par=lambda v:bin(v).count('1')&1
def solve_gf2(rows,n):  # rows (mask,rhs), n unknowns; None if inconsistent/underdetermined
    piv={}
    for m,r in rows:
        while m:
            h=m.bit_length()-1
            if h not in piv: piv[h]=(m,r); break
            m^=piv[h][0]; r^=piv[h][1]
        else:
            if r: return None
    if len(piv)<n: return None
    x=0
    for h in sorted(piv):
        m,r=piv[h]; v=r^par(m&x&((1<<h)-1)); x|=v<<h
    return x
def ransac(eq,n,iters=20000,seed=1,good=None):
    rnd=random.Random(seed); best=None
    for _ in range(iters):
        s=solve_gf2(rnd.sample(eq,min(len(eq),n+2)),n)
        if s is None: continue
        bad=sum(par(m&s)!=r for m,r in eq)
        if best is None or bad<best[0]: best=(bad,s)
        if good is not None and bad<=good: break
    return best
