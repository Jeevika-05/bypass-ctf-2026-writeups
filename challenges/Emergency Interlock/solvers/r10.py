import sys,os,zlib; sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
from lib import *
d,e=load(10); j=e['parity-card.json']; N=j['width']**2
eq=[(sum(1<<c for c in p['cells']),p['parity']) for p in j['parities']]
eq+=[(1<<int(c),v) for c,v in j['known'].items()]
piv={}
for m,b in eq:
    while m:
        h=m.bit_length()-1
        if h not in piv: piv[h]=(m,b); break
        m^=piv[h][0]; b^=piv[h][1]
    else: assert b==0
free=[i for i in range(N) if i not in piv]; print('free',len(free))
sols=[]
for vals in itertools.product((0,1),repeat=len(free)):
    x=sum(v<<i for v,i in zip(vals,free))
    for h in sorted(piv):
        m,b=piv[h]
        if (bin(m&x&~(1<<h)).count('1')+b)&1: x|=1<<h
    s=''.join(str(x>>i&1) for i in range(N))
    if zlib.crc32(s.encode())==j['checksum']: sols.append(s)
assert len(sols)==1
save(10,sols[0])
