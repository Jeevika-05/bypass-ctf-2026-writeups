from solve_stage0 import *
from collections import Counter
import zlib,hashlib,json,os
def initial():
    tr=list(traces())
    S=[run(b,[dec(p) for p in ph]) for b,ph,e in tr];X=[e for *_,e in tr]
    st=[None]*80
    for i in range(80):
        n,j,k=max((c,j,v) for j in range(80) for v,c in Counter(X[t][i]^S[t][j] for t in range(len(tr))).most_common(1))
        assert st[j] is None
        st[j]=TERM[i]^k
    return bytes(inv(st,[dec(P[j:j+3]) for j in range(0,len(P),3)]))
def cts():
    A=R('ARCV');i=0;o=[]
    while i<len(A):
        n=int.from_bytes(A[i:i+4],'big');o.append(A[i+4:i+4+n]);i+=4+n
    return o
def unlock(ct,seq,prev):
    ks=hashlib.shake_256(b'HA'+seq.to_bytes(4,'big')+prev.encode()).digest(len(ct))
    return zlib.decompress(bytes(a^b for a,b in zip(ct,ks)))
if __name__=='__main__':
    f=initial();print(f)
    n=f[2];d=f[3:3+n];crc=f[3+n:7+n]
    print(n,d,crc.hex(),hex(zlib.crc32(d)),hex(zlib.crc32(f[:3+n])))
    C=cts();print(len(C),[len(c) for c in C])
    m=unlock(C[0],1,d.decode())
    os.makedirs('work/cvm4',exist_ok=True);open('work/cvm4/01.bin','wb').write(m)
    print(len(m),m[:1500])
