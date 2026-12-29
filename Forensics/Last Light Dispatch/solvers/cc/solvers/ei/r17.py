import sys,os,zlib; sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
from lib import *
d,e=load(17); cal=e['calibration.json']; cap=e['capture.json']; p=cal['modulus']
L=cal['channel_labels']; n=6
perm=[]
for k in range(n):
    sc=[sum(l['exported'][k]==l['canonical'][i] for l in L) for i in range(n)]
    perm.append(sc.index(max(sc))); assert max(sc)>=len(L)-cal['label_faults']
assert sorted(perm)==list(range(n))
S=cal['samples']; X=[s['stimulus']+[1] for s in S]
def canon(v):
    c=[0]*n
    for k,i in enumerate(perm): c[i]=v[k]
    return c
Y=[canon(s['exported']) for s in S]; random.seed(1); A=[]
for o in range(n):
    best=(99,None)
    for it in range(1000):
        I=random.sample(range(len(S)),7); c=modsolve([X[i] for i in I],[Y[i][o] for i in I],p)
        if c is None: continue
        bad=sum((sum(a*b for a,b in zip(x,c))-y[o])%p!=0 for x,y in zip(X,Y))
        if bad<best[0]: best=(bad,c)
    print(o,best[0]); A.append(best[1])
bad=sorted(s['id'] for s,x,y in zip(S,X,Y) if any((sum(a*b for a,b in zip(x,A[o]))-y[o])%p for o in range(n)))
assert len(bad)==cal['sample_faults'],bad
prev=cap['initial_feedback']; msg=''
for blk in cap['blocks']:
    c=canon(blk)
    z=modsolve([r[:n] for r in A],[(c[o]-A[o][n])%p for o in range(n)],p)
    msg+=''.join(cap['alphabet'][(a-b)%p] for a,b in zip(z,prev)); prev=c
ok=[m for m in (msg,msg.rstrip(cap['alphabet'][0]),msg.rstrip('X')) if zlib.crc32(m.encode())==cap['crc32']]
print(ok[:1]); save(17,ok[0]+'|'+','.join(bad))
