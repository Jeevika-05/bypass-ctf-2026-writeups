from lib import *
import zlib
def lev(a,b):
    d=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        p=d[0];d[0]=i
        for k,y in enumerate(b,1):p,d[k]=d[k],min(d[k]+1,d[k-1]+1,p+(x!=y))
    return d[-1]
def scar():
    j=load(23,1,'inscriptions.json');A=j['alphabet'];n=j['original_length'];out={}
    for r in j['records']:
        sols=set()
        for c in r['copies']:
            base={c[:i]+c[i+1:] for i in range(len(c))} if len(c)==n+1 else {c[:i]+x+c[i:] for i in range(len(c)+1) for x in A}
            for b in base:
                bb=b.encode()
                for i in range(n):
                    h=zlib.crc32(bb[:i]);t=bb[i+1:]
                    for x in A:
                        if zlib.crc32(t,zlib.crc32(x.encode(),h))==r['crc32']:
                            s=b[:i]+x+b[i+1:]
                            if all(lev(s,q)<=2 for q in r['copies']):sols.add(s)
            if sols:break
        assert len(sols)==1,sols;out[r['index']]=sols.pop()
    return ''.join(out[k] for k in sorted(out))
def lat():
    j=load(23,2,'binary-calibration.json');w=j['width'];F=[]
    for bit in range(w):
        s=[((x<<1)|1,y>>bit&1) for x,y in j['traces']]
        m=lpn(s,1,w+1,j['max_faults_per_output_bit']);assert m is not None;F.append(m)
    out=[]
    for y in j['capture']:
        r=gf2solve([(m>>1,(y>>b&1)^(m&1)) for b,m in enumerate(F)],w);assert r and not r[1]
        out.append('%05x'%sum(v<<i for i,v in enumerate(r[0])))
    return ','.join(out)
save(23,[scar(),lat()])
