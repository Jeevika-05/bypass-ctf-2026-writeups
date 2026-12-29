import json,hashlib,random,itertools,os,sys
import numpy as np
from collections import Counter,defaultdict
def load(rec,part,name='observations.json'):return json.load(open('work/rec/%02d/%d/%s'%(rec,part,name),encoding='utf-8'))
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def chk(j,s):
    ok=sha(s)==j['answer_sha256'];print('sha256', 'OK' if ok else 'MISMATCH',s[:200]);assert ok;return s
def save(rec,a):open('answers/%02d.txt'%rec,'w',newline='',encoding='utf-8').write('\n'.join(a));print('saved',rec)
def solve_mod(A,b,p):
    """unique solution of square/overdetermined A x=b mod prime p, else None"""
    M=np.concatenate([np.array(A,dtype=np.int64)%p,np.array(b,dtype=np.int64).reshape(len(A),-1)%p],axis=1);n=len(A[0]);r=0
    for c in range(n):
        nz=np.nonzero(M[r:,c])[0]
        if len(nz)==0:return None
        k=r+nz[0]
        if k!=r:M[[r,k]]=M[[k,r]]
        M[r]=M[r]*pow(int(M[r,c]),-1,p)%p
        f=M[:,c].copy();f[r]=0;M=(M-f[:,None]*M[r])%p;r+=1
    return M[:n,n:]
def ransac(A,b,p,need,tries=10**6,seed=1):
    A=np.array(A,dtype=np.int64)%p;b=np.array(b,dtype=np.int64)%p;n=A.shape[1];rng=np.random.default_rng(seed)
    for t in range(tries):
        i=rng.choice(len(A),n,replace=False);x=solve_mod(A[i],b[i],p)
        if x is None:continue
        g=int(((A@x[:,0]-b)%p==0).sum())
        if g>=need:print('ransac',t,'tries, agree',g,'/',len(A));return x[:,0]

def gf2solve(rows,nv):
    """rows = [(mask,bit)]; returns (solution, free_vars) or None if inconsistent"""
    piv={}
    for m,b in rows:
        for c,(pm,pb) in piv.items():
            if m>>c&1:m^=pm;b^=pb
        if not m:
            if b:return None
            continue
        c=m.bit_length()-1
        for k,(pm,pb) in list(piv.items()):
            if pm>>c&1:piv[k]=(pm^m,pb^b)
        piv[c]=(m,b)
    return [piv[i][1] if i in piv else 0 for i in range(nv)],[i for i in range(nv) if i not in piv]

def lpn(samples,outbits,nv,maxf,seed=1,tries=20000):
    """samples=[(mask,bit)] -> mask solution agreeing with >= len-maxf"""
    rnd=random.Random(seed)
    for t in range(tries):
        s=rnd.sample(samples,min(len(samples),nv+3));r=gf2solve(s,nv)
        if not r or r[1]:continue
        w=sum(b<<i for i,b in enumerate(r[0]))
        if sum(bin(m&w).count('1')&1!=b for m,b in samples)<=maxf:return w
