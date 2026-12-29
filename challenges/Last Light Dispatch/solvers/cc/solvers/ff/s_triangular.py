import hashlib, itertools
from gf2 import solve_gf2, par
def solve(d):
    w=d['width']; pr=d['probes']; model=[]
    for i in range(w):
        found=[]
        pairs=list(itertools.combinations(range(i),2)) if i>=2 else [None]
        for p in pairs:
            eq=[]
            for x,o in pr:
                t=((o>>i)^(x>>i))&1
                if p: t^=(x>>p[0])&(x>>p[1])&1
                eq.append(((x&((1<<i)-1))|(1<<i), t))
            s=solve_gf2(eq,i+1)
            if s is not None: found.append((p,s))
        assert len(found)==1,(i,len(found))
        model.append(found[0])
    out=b''
    for o in d['target']:
        x=0
        for i,(p,s) in enumerate(model):
            b=((o>>i)&1)^par(s&(x|(1<<i)))
            if p: b^=(x>>p[0])&(x>>p[1])&1
            x|=b<<i
        out+=x.to_bytes(3,'little')
    out=out.rstrip(b'\0')
    print(out, hashlib.sha256(out).hexdigest()==d['answer_sha256'])
    assert hashlib.sha256(out).hexdigest()==d['answer_sha256']
    return out.decode()
