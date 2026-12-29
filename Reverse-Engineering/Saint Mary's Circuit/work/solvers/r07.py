import json,hashlib,itertools
from collections import Counter,defaultdict
# ---- part 1: feedback alphabet
e=json.loads(open('rec07_1.json','rb').read())[0]['json'];P=e['probes'];M=251
def tryorder(sw):
    best=None
    for p in range(5,11):
        for a in range(M):
            cls=defaultdict(Counter)
            for pr in P:
                m,c=(pr[1],pr[0]) if sw else (pr[0],pr[1])
                for i in range(len(m)):
                    prev=c[i-1] if i>0 else None
                    d=(c[i]-m[i]-(a*prev if prev is not None else 0))%M
                    cls[(i%p) if i>0 else -1][d]+=1
            # residue 0 gets two classes: i=0 (iv) and i=p,2p,..; treat separately
            mism=sum(sum(c.values())-c.most_common(1)[0][1] for c in cls.values())
            if best is None or mism<best[0]: best=(mism,p,a,cls)
    return best
for sw in (0,1):
    b=tryorder(sw);print(sw,b[:3])
mism,p,a,cls=tryorder(0)
K={k:c.most_common(1)[0][0] for k,c in cls.items()};print(K)
c=e['target'];m=[]
for i in range(len(c)):
    if i==0: m.append((c[0]-K[-1])%M)
    else: m.append((c[i]-K[i%p]-a*c[i-1])%M)
a1=bytes(m).decode();print(a1,hashlib.sha256(a1.encode()).hexdigest()==e['answer_sha256'])
# ---- part 2: noncommuting operations
d=json.loads(open('rec07_2.json','rb').read())[0]['json'];q=d['p'];n=5
bylab=defaultdict(list)
for lab,b,af in d['probes']: bylab[lab].append((b,af))
ops={}
for lab,pr in bylab.items():
    best=None
    for i in range(n):
        for j in range(n):
            if i==j: continue
            for (b1,a1_),(b2,a2_) in itertools.combinations(pr,2):
                # a1_[i]-b1[i] = a*b1[j]+b
                dj=(b1[j]-b2[j])%q
                if dj==0: continue
                a=((a1_[i]-b1[i])-(a2_[i]-b2[i]))*pow(dj,-1,q)%q
                if a==0: continue
                bb=(a1_[i]-b1[i]-a*b1[j])%q
                ok=sum(af[i]==(b[i]+a*b[j]+bb)%q and all(af[k]==b[k] for k in range(n) if k!=i) for b,af in pr)
                if best is None or ok>best[0]: best=(ok,i,j,a,bb)
    ops[lab]=best;print(lab,len(pr),best)
cells=list(d['terminal'])
for ch in reversed(d['program']):
    _,i,j,a,b=ops[ch];cells[i]=(cells[i]-a*cells[j]-b)%q
a2=','.join(map(str,cells));print(a2,hashlib.sha256(a2.encode()).hexdigest()==d['answer_sha256'])
open('ans/7.txt','w').write(a1+'\n'+a2)
