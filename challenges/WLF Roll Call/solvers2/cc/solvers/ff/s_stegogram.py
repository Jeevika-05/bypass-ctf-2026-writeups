import hashlib
from collections import Counter
def solve(d):
    pr=d['probes']; ch=d['channel']
    # physical bit j = logical bit i ^ x
    mp={}
    for j in range(8):
        best=None
        for i in range(8):
            a=sum(((l>>i)&1)==((p>>j)&1) for l,p in pr)
            for x,s in ((0,a),(1,len(pr)-a)):
                if best is None or s>best[0]: best=(s,i,x)
        mp[j]=best
    print({j:(v[1],v[2],len(pr)-v[0]) for j,v in mp.items()})
    def toL(p):
        r=0
        for j,(s,i,x) in mp.items(): r|=(((p>>j)&1)^x)<<i
        return r
    nib=[]
    for p in ch:
        w=toL(p)&0x7f
        bits={k:(w>>(k-1))&1 for k in range(1,8)}
        syn=0
        for k in range(1,8):
            if bits[k]: syn^=k
        if syn: bits[syn]^=1
        nib.append((bits[3]<<3)|(bits[5]<<2)|(bits[6]<<1)|bits[7])
    msg=bytes((nib[i]<<4)|nib[i+1] for i in range(0,len(nib),2))
    print(msg, hashlib.sha256(msg).hexdigest()==d['answer_sha256'])
    return msg.decode()
