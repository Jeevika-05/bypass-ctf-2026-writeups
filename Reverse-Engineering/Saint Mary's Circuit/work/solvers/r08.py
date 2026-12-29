import json,itertools,random,zlib
from collections import Counter
# ---- part 1: reversible loom
d=json.loads(open('rec08_1.json','rb').read())[0]['json'];w=d['width'];MASK=(1<<w)-1
def F(row,rule,lefthi):
    # cells: bit i of integer = cell i (cell 0 leftmost) when lefthi==0 ; reversed otherwise
    out=0
    for i in range(w):
        if lefthi==0: l=(row>>((i-1)%w))&1;c=(row>>i)&1;r=(row>>((i+1)%w))&1
        else: l=(row>>((i+1)%w))&1;c=(row>>i)&1;r=(row>>((i-1)%w))&1
        out|=((rule>>(4*l+2*c+r))&1)<<i
    return out
def rotl(x,k):  # rotate integer-bit-index-wise
    k%=w;return ((x<<k)|(x>>(w-k)))&MASK if k else x
def rotr(x,k): return rotl(x,w-k%w)
sols=[]
for lefthi in (0,1):
    for rule in range(256):
        # precompute F table via bytes? do direct sim on first calibration to filter
        for rot_name,rf in (('A',rotl),('B',rotr)):
            for r in range(w):
                ok=True
                for c in d['calibration'][:3]+d['calibration'][3:]:
                    A,B=c['initial']
                    for _ in range(c['steps']): A,B=B,A^F(B,rule,lefthi)
                    if [rf(A,r),rf(B,r)]!=c['exported']: ok=False;break
                if ok: sols.append((lefthi,rule,rot_name,r))
print(sols)
rule=204
def run(rotname,r):
    A,B=d['exported_terminal']
    rf=rotr if rotname=='A' else rotl   # undo export
    A,B=rf(A,r),rf(B,r)
    for _ in range(d['main_steps']): A,B=B^A,A   # inverse of (A,B)->(B,A^B)
    return A,B
cand1={}
for nm,r in (('A',35),('B',12)):
    A0,B0=run(nm,r);cand1[nm]='%d,%d,%d,%d'%(rule,r,A0,B0)
print(cand1)
# ---- part 2: prism matrix
dd=json.loads(open('rec08_2.json','rb').read());cal=[e['json'] for e in dd if e['name']=='calibration.json'][0];cap=[e['json'] for e in dd if e['name']=='capture.json'][0]
p=cal['modulus'];n=6
# permutation from labels: exported[k]=canonical[perm[k]]
votes=Counter()
for lab in cal['channel_labels']:
    try: votes[tuple(lab['canonical'].index(x) for x in lab['exported'])]+=1
    except ValueError: pass
perm=votes.most_common(1)[0][0];print(votes.most_common(2),perm)
def solve_lin(M,rhs):
    m=len(M);k=len(M[0]);w=len(rhs[0])
    A=[M[i][:]+rhs[i][:] for i in range(m)];r=0
    for c in range(k):
        pr=next((i for i in range(r,m) if A[i][c]%p),None)
        if pr is None: return None
        A[r],A[pr]=A[pr],A[r];iv=pow(A[r][c],-1,p);A[r]=[v*iv%p for v in A[r]]
        for i in range(m):
            if i!=r and A[i][c]:
                f=A[i][c];A[i]=[(a-f*b)%p for a,b in zip(A[i],A[r])]
        r+=1
    for i in range(r,m):
        if any(A[i][k:]): return None
    return [A[i][k:] for i in range(k)]
S=cal['samples'];random.seed(3)
def canon_out(ex):
    o=[0]*n
    for k in range(n): o[perm[k]]=ex[k]
    return o
CO=[(s['id'],s['stimulus'],canon_out(s['exported'])) for s in S]
while True:
    sub=random.sample(CO,n+1)
    sol=solve_lin([x+[1] for _,x,_ in sub],[o for _,_,o in sub])
    if sol is None: continue
    def pred(x): return [(sum(sol[i][j]*x[i] for i in range(n))+sol[n][j])%p for j in range(n)]
    bad=[i for i,x,o in CO if pred(x)!=o]
    if len(bad)==cal['sample_faults']: break
print(sorted(bad))
# invert affine: o = x*Msol + b  ; solve x
Mx=[[sol[i][j] for i in range(n)] for j in range(n)]
alpha=cap['alphabet'];prev=cap['initial_feedback'];msg=[]
for blk in cap['blocks']:
    o=canon_out(blk)
    x=[v[0] for v in solve_lin(Mx,[[(o[j]-sol[n][j])%p] for j in range(n)])]
    msg+=[(x[i]-prev[i])%p for i in range(n)];prev=o
text=''.join(alpha[v] for v in msg);print(text,zlib.crc32(text.encode())==cap['crc32'])
a2=text+'|'+','.join(sorted(bad));print(a2)
open('cand8_A.txt','w').write(cand1['A']+'\n'+a2);open('cand8_B.txt','w').write(cand1['B']+'\n'+a2)
