import numpy as np
from collections import Counter
exec(open("code.py").read().split("if __name__==")[0])
def full(s): return [s[0,:], s[:,0], s[23,:], s[:,23]]
S=[]; inks=Counter()
for c in C:
    sc=[]
    for o,s in c:
        inside=sum(int((e[4:19]!=0).sum()) for e in full(s)); out_=sum(int((e!=0).sum()) for e in full(s))-inside
        sc.append((out_,o,s))
    sc.sort(key=lambda x:x[0]); S.append(sc)
print('outside counts best/other',Counter((a[0][0],a[1][0]) for a in S))
for a in S: inks.update(int(v) for e in edges(a[0][2]) for v in e)
print(inks)
ws=np.array([w for a in S for w in [sum((int(v)&1)<<i for i,v in enumerate(e)) for e in edges(a[0][2])]])
print('weights',sorted(Counter(bin(w).count('1') for w in ws).items()))
for L in (181,len(book)):
    B=np.array([W[d] for d in book[:L]])
    print(L,sorted(Counter(min(bin(w^b).count('1') for b in B) for w in ws).items()))
