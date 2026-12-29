import hashlib
from collections import Counter
def solve(d):
    pr=d['probes']; n=32; mp={}
    for j in range(n):
        best=None
        for i in range(n):
            for x in (0,1):
                s=sum(((o>>j)&1)==(((a>>i)&1)^x) for a,o in pr)
                if best is None or s>best[0]: best=(s,i,x)
        mp[j]=best
    print(sorted(set(v[1] for v in mp.values())).__len__(), min(v[0] for v in mp.values()),len(pr))
    out=b''
    for o in d['target']:
        a=0
        for j,(s,i,x) in mp.items(): a|=(((o>>j)&1)^x)<<i
        out+=a.to_bytes(4,'little')
    print(out,hashlib.sha256(out).hexdigest()==d['answer_sha256']); return out.decode()
