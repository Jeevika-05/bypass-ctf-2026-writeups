from lib import *
import zlib
def carry():
    j=load(24,1);p=j['p'];A=[];B=[]
    for xs,ys in j['probes']:
        s=[0,0,1,0] # coeffs of a,b,S0, const
        for x,y in zip(xs,ys):
            A.append([(x+s[0])%p,(1+s[1])%p,s[2]]);B.append((y-s[3])%p)
            s=[(4*s[0]+x)%p,(4*s[1]+1)%p,4*s[2]%p,(4*s[3]+5*x)%p]
    r=solve_mod(A,B,p);assert r is not None;a,b,S=[int(v) for v in r[:,0]]
    t=j['target'];L=t if isinstance(t[0],list) else [t]
    out=''
    for seq in L:
        s=S
        for y in seq:
            x=(y-b-s)*pow(a,-1,p)%p;out+=chr(x);s=(3*s+5*x+y)%p
    return chk(j,out.rstrip('\0'))
def nonlin():
    j=load(24,2,'logic-samples.json')
    mon=[0]+[1<<i for i in range(8)]+[(1<<a)|(1<<b) for a,b in itertools.combinations(range(8),2)]
    ev=lambda x:sum(1<<k for k,m in enumerate(mon) if x&m==m)
    F=[lpn([(ev(x),y>>bit&1) for x,y in j['examples']],1,len(mon),len(j['examples'])//8,tries=200000) for bit in range(8)]
    assert None not in F
    T=[sum((bin(ev(x)&F[b]).count('1')&1)<<b for b in range(8)) for x in range(256)];assert len(set(T))==256
    inv={v:i for i,v in enumerate(T)};m=bytes(inv[c] for c in j['ciphertext'])
    for body in (m,):
        if zlib.crc32(body)!=j['crc32']:print('crc?',body)
    return '%s|%s'%(m.decode(),''.join('%02x'%v for v in T))
save(24,[carry(),nonlin()])
