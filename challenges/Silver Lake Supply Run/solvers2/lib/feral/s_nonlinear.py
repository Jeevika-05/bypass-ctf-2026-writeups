import zlib, itertools
from gf2 import ransac, par
def solve(d):
    mons=[0]+[1<<i for i in range(8)]+[(1<<i)|(1<<j) for i,j in itertools.combinations(range(8),2)]
    feat=lambda x:sum(1<<k for k,m in enumerate(mons) if x&m==m)
    F=[feat(x) for x in range(256)]
    models=[]
    for j in range(8):
        eq=[(F[x],(o>>j)&1) for x,o in d['examples']]
        bad,s=ransac(eq,len(mons),iters=40000,seed=j)
        print(' bit',j,'faults',bad); models.append(s)
    perm=[sum(par(F[x]&models[j])<<j for j in range(8)) for x in range(256)]
    assert len(set(perm))==256
    inv={v:x for x,v in enumerate(perm)}
    msg=bytes(inv[c] for c in d['ciphertext'])
    print(msg, zlib.crc32(msg)==d['crc32'])
    assert zlib.crc32(msg)==d['crc32']
    return msg.decode()+'|'+''.join('%02x'%v for v in perm)
