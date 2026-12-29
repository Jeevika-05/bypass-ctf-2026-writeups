import json,sys,os,random,itertools,hashlib
import numpy as np
ROOT=os.path.dirname(os.path.abspath(__file__))
def load(n):
    d=json.load(open(os.path.join(ROOT,'work','rec','%d.txt'%n)))
    return d,{e['name']:e.get('json',e) for e in d.get('evidence',[])}
def save(n,ans):
    open(os.path.join(ROOT,'work','ans','%d.txt'%n),'w',newline='').write(ans); print('ANS',n,ans)
def modsolve(M,y,p):
    """solve M x = y mod prime p, None if singular"""
    n=len(M[0]); A=[list(map(lambda v:int(v)%p,r))+[int(b)%p] for r,b in zip(M,y)]
    r=0
    for c in range(n):
        piv=next((i for i in range(r,len(A)) if A[i][c]),None)
        if piv is None: return None
        A[r],A[piv]=A[piv],A[r]; inv=pow(A[r][c],p-2,p); A[r]=[v*inv%p for v in A[r]]
        for i in range(len(A)):
            if i!=r and A[i][c]:
                f=A[i][c]; A[i]=[(a-f*b)%p for a,b in zip(A[i],A[r])]
        r+=1
    return [A[i][n] for i in range(n)]

def gf2fit(rows,bits,nvar,seed=1,tries=300):
    """noisy GF(2) linear fit: returns (mismatches, solution mask)"""
    rnd=random.Random(seed); best=(10**9,0)
    for _ in range(tries):
        piv={}
        for i in rnd.sample(range(len(rows)),len(rows)):
            m,b=rows[i],bits[i]
            while m:
                h=m.bit_length()-1
                if h not in piv: piv[h]=(m,b); break
                m^=piv[h][0]; b^=piv[h][1]
            if len(piv)==nvar: break
        c=0
        for h in sorted(piv):
            m,b=piv[h]
            if (bin(m&c&~(1<<h)).count('1')+b)&1: c|=1<<h
        bad=sum((bin(r&c).count('1')&1)!=b for r,b in zip(rows,bits))
        if bad<best[0]: best=(bad,c)
    return best
