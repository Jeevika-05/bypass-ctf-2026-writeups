import hashlib
from collections import Counter
def solve(d):
    pr=d['probes']; n=7; mp={}
    for j in range(n):
        best=None
        for i in range(n):
            c=Counter(e[j]^l[i] for l,e in pr); m,cnt=c.most_common(1)[0]
            if best is None or cnt>best[0]: best=(cnt,i,m)
        mp[j]=best[1:]; print('export pos',j,'<- logical',best[1],'mask',best[2],'votes',best[0],'/',len(pr))
    out=bytearray()
    for row in d['target']:
        L=[None]*n
        for j,v in enumerate(row):
            if v is not None: i,m=mp[j]; L[i]=v^m
        miss=[i for i in range(n) if L[i] is None]; assert len(miss)==1
        x=0
        for v in L:
            if v is not None: x^=v
        L[miss[0]]=x
        out+=bytes(L[:6])
    print(out,hashlib.sha256(out).hexdigest()==d['answer_sha256'])
    return out.decode()
