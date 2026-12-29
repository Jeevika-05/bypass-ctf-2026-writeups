import json,math,itertools
import numpy as np
o=json.load(open('page01.json'))['evidence']
cat=o[0]['json']['stars'];pl=o[1]['json']
ids=[s[0] for s in cat];C=np.array([[s[1],s[2]] for s in cat],float)
idx={i:k for k,i in enumerate(ids)}
D=np.array(pl['detected_stars'],float);F=np.array(pl['fiducials'],float)
cand=[idx[i] for i in pl['possible_fiducial_ids']]
print(len(cand),len(D),len(F),pl['genuine_stars'])
tol=pl['matching_tolerance'];lo,hi=pl['scale_bounds']
P=np.vstack([D,F])  # fiducials may or may not be inside detected
def tf(a1,a2,b1,b2,refl):
    # map catalog pts a1,a2 -> plate b1,b2 ; as complex numbers; reflection flips y of catalog first
    ca=lambda p:complex(p[0],-p[1] if refl else p[1])
    za1,za2=ca(a1),ca(a2);zb1,zb2=complex(*b1),complex(*b2)
    if abs(za2-za1)<1e-9: return None
    m=(zb2-zb1)/(za2-za1)
    return m,zb1-m*za1
def apply(m,t,refl):
    z=C[:,0]+1j*(-C[:,1] if refl else C[:,1])
    w=m*z+t
    return np.c_[w.real,w.imag]
best=[]
for refl in (False,True):
  for (i,j) in itertools.permutations(range(5),2):
    if i>j: continue
    for a,b in itertools.permutations(cand,2):
        r=tf(C[a],C[b],F[i],F[j],refl)
        if r is None: continue
        m,t=r
        if not(lo<=abs(m)<=hi): continue
        W=apply(m,t,refl)
        # count catalog stars within tol of any detected
        d=np.sqrt(((W[:,None,:]-D[None,:,:])**2).sum(2))
        mt=(d.min(1)<=tol*abs(m)**0 ).sum()
        best.append((mt,refl,i,j,a,b))
best.sort(reverse=True);print(best[:5])
res=set()
for mt,refl,i,j,a,b in best:
    if mt<42: break
    m,t=tf(C[a],C[b],F[i],F[j],refl)
    # refine: LS on matched pairs
    for _ in range(3):
        W=apply(m,t,refl)
        d=np.sqrt(((W[:,None,:]-D[None,:,:])**2).sum(2))
        ci=np.where(d.min(1)<=tol)[0];di=d.argmin(1)[ci]
        z=C[ci,0]+1j*(-C[ci,1] if refl else C[ci,1]);w=D[di,0]+1j*D[di,1]
        zc,wc=z.mean(),w.mean()
        m=((z-zc).conj()*(w-wc)).sum()/((z-zc).conj()*(z-zc)).sum();t=wc-m*zc
    W=apply(m,t,refl)
    d=np.sqrt(((W[:,None,:]-D[None,:,:])**2).sum(2))
    stars=tuple(sorted(ids[k] for k in np.where(d.min(1)<=tol)[0]))
    dF=np.sqrt(((W[cand][:,None,:]-F[None,:,:])**2).sum(2))
    fid=[]
    for fi in range(5):
        ok=[pl['possible_fiducial_ids'][k] for k in range(len(cand)) if dF[k,fi]<=tol]
        fid.append(ok)
    res.add((stars,tuple(map(tuple,fid)),len(stars),round(abs(m),4)))
print(len(res))
for r in res: print(r[2],r[3],r[1]); 
r=list(res)[0]
stars=r[0];fids=sorted(f[0] for f in r[1])
ans=','.join(stars)+'|'+','.join(fids);print(ans)
open('ans/1.txt','w').write(ans)
