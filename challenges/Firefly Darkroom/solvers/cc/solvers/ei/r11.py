import sys,os,zlib; sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
from lib import *
d,e=load(11); j=e['logic-samples.json']; ex=j['examples']
mons=[0]+[1<<i for i in range(8)]+[1<<i|1<<k for i in range(8) for k in range(i+1,8)]
row=lambda x:sum(1<<n for n,m in enumerate(mons) if x&m==m)
rows=[row(x) for x,y in ex]; random.seed(1)
def fit(bit):
    best=(10**9,None)
    for it in range(3000):
        order=random.sample(range(len(ex)),len(ex)); piv={}
        for i in order:
            m,b=rows[i],ex[i][1]>>bit&1
            while m:
                h=m.bit_length()-1
                if h not in piv: piv[h]=(m,b); break
                m^=piv[h][0]; b^=piv[h][1]
            if len(piv)==len(mons): break
        c=0
        for h in sorted(piv):
            m,b=piv[h]
            if (bin(m&c&~(1<<h)).count('1')+b)&1: c|=1<<h
        bad=sum((bin(rows[i]&c).count('1')&1)!=(ex[i][1]>>bit&1) for i in range(len(ex)))
        if bad<best[0]: best=(bad,c)
    return best
fs=[fit(b) for b in range(8)]
print('errors per bit',[f[0] for f in fs])
P=[sum((bin(row(x)&fs[b][1]).count('1')&1)<<b for b in range(8)) for x in range(256)]
assert len(set(P))==256
inv={y:x for x,y in enumerate(P)}
m=bytes(inv[c] for c in j['ciphertext']); assert zlib.crc32(m)==j['crc32']
save(11,m.decode()+'|'+bytes(P).hex())
