def solve(d):
    w=d['width']; M=(1<<w)-1
    def rotl(x,r): r%=w; return ((x<<r)|(x>>(w-r)))&M if r else x
    def F(B,rule,leftm):
        out=0
        for i in range(w):
            l=(B>>((i+leftm)%w))&1; c=(B>>i)&1; r=(B>>((i-leftm)%w))&1
            if (rule>>(4*l+2*c+r))&1: out|=1<<i
        return out
    def step(A,B,rule,leftm): return B, A^F(B,rule,leftm)
    cal=d['calibration']; hits=[]
    for leftm in (-1,1):
        for rule in range(256):
            # derive rotation candidates from first calibration, then verify all
            for rot in range(w):
                ok=True
                for c in cal:
                    A,B=c['initial']
                    for _ in range(c['steps']): A,B=step(A,B,rule,leftm)
                    if (rotl(A,rot),rotl(B,rot))!=tuple(c['exported']): ok=False;break
                if ok: hits.append((leftm,rule,rot))
    print('hits',hits)
    assert len(hits)>=1
    leftm,rule,rot=hits[0]
    Ae,Be=d['exported_terminal']; A=rotl(Ae,w-rot); B=rotl(Be,w-rot)
    for _ in range(d['main_steps']):
        # (A,B)=(B0, A0^F(B0)) -> B0=A, A0=B^F(A)
        A,B=B^F(A,rule,leftm),A
    return '%d,%d,%d,%d'%(rule,rot,A,B)
