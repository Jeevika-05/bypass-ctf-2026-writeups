import numpy as np
from collections import Counter
exec(open('stones.py').read().split("if __name__")[0])
DP=[p for p in range(1,16) if p&(p-1)]      # data positions 3,5,6,7,9..15
def enc(d):
    w=0; syn=0
    for i,p in enumerate(DP):
        if d>>i&1: w|=1<<(p-1); syn^=p
    for k in range(4):
        if syn>>k&1: w|=1<<((1<<k)-1)
    return w
W=[enc(d) for d in range(2048)]
book=[]
for d in range(2048):
    if all(bin(W[d]^W[e]).count('1')>=4 for e in book): book.append(d)
print(len(book),book[:20])
words=[[[sum((int(v)&1)<<i for i,v in enumerate(e)) for e in edges(s)] for o,s in c] for c in C]
if __name__=='__main__':
    for L in (181,len(book)):
        B=[W[d] for d in book[:L]]
        h=Counter()
        for st in words:
            for cand in st:
                for w in cand: h[min(bin(w^b).count('1') for b in B)]+=1
        print('book',L,'distance histogram',sorted(h.items()))
    print('data values (syndrome-corrected):', sorted(Counter(sum((( (w)>>(p-1))&1)<<i for i,p in enumerate(DP)) for st in words for cand in st for w in cand).items())[:40])
