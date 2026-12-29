import hashlib
from collections import Counter
M=251
def solve(d):
    pr=d['probes']; sols=[]
    for p in range(5,11):
        for a in range(M):
            k=[Counter() for _ in range(p)]; ivs=[]
            for m,c in pr:
                for i in range(1,len(m)): k[i%p][(c[i]-m[i]-a*c[i-1])%M]+=1
            bad=sum(sum(c.values())-c.most_common(1)[0][1] for c in k if c)
            if bad<=3: sols.append((bad,p,a,[c.most_common(1)[0][0] for c in k]))
            if False: sols.append((p,a,[c.most_common(1)[0][0] for c in k]))
    print([(s[0],s[1],s[2]) for s in sols])
    for bad_,p,a,k in sols:
        if a==0: continue
        ivs=Counter()
        for m,c in pr: ivs[((c[0]-m[0]-k[0])*pow(a,-1,M))%M]+=1
        iv=ivs.most_common(1)[0][0]; out=[]; prev=iv
        for i,c in enumerate(d['target']):
            out.append((c-k[i%p]-a*prev)%M); prev=c
        try: msg=bytes(out).decode('ascii')
        except Exception: continue
        if hashlib.sha256(msg.encode()).hexdigest()==d['answer_sha256']:
            print(p,a,iv,msg); return msg
    raise Exception('none')
