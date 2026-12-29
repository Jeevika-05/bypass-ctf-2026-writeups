from lib import *
import zlib
def img():
    j=load(13,1,'parity-card.json')
    rows=[(1<<int(k),v) for k,v in j['known'].items()]+[(sum(1<<c for c in set(q['cells'])),q['parity']) for q in j['parities']]
    x,free=gf2solve(rows,169);assert not free,free;s=''.join(map(str,x));assert zlib.crc32(s.encode())==j['checksum'];return s
def tri():
    j=load(13,2);w=j['width'];P=j['probes'];fs=[]
    for i in range(w):
        found=[]
        for pr in (list(itertools.combinations(range(i),2)) if i>=2 else [None]):
            rows=[]
            for x,y in P:
                m=1|((x&((1<<i)-1))<<1)
                if pr:m|=((x>>pr[0]&1)&(x>>pr[1]&1))<<(i+1)
                rows.append((m,(y^x)>>i&1))
            r=gf2solve(rows,i+2)
            if r and (not pr or r[0][i+1]==1):found.append((r[0],pr));break
        assert found,i;fs.append(found[0])
    def inv(y):
        x=0
        for i,(c,pr) in enumerate(fs):
            v=(y>>i&1)^c[0]^(bin(x&((1<<i)-1)&(sum(c[b+1]<<b for b in range(i)))).count('1')&1)
            if pr:v^=(x>>pr[0]&1)&(x>>pr[1]&1)
            x|=v<<i
        return x
    b=b''.join(inv(t).to_bytes(3,'little') for t in j['target'])
    return chk(j,b.rstrip(b'\0').decode())
save(13,[img(),tri()])
