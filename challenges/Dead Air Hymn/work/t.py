from stage2lib import items
import numpy as np
q=items(open('records/35.bin','rb').read())[0]; d=q['observations'][0]['json']
p=np.array(d['pilot'],float); r=np.array(d['recording'],float); print(len(p),len(r),p[:8])
w=p[:14]; c=np.array([np.dot(p[i:i+14],w)/np.linalg.norm(p[i:i+14])/np.linalg.norm(w) for i in range(len(p)-14)])
pk=[i for i in range(len(c)) if c[i]>0.9 and c[i]==c[max(0,i-30):i+30].max()]
print(len(pk),pk,np.diff(pk).tolist()); print(np.round(c[pk],2).tolist())
def fit(x,ph):
    A=np.c_[np.cos(ph),np.sin(ph)]; c=np.linalg.lstsq(A,x,rcond=None)[0]; return ((x-A@c)**2).mean()**.5, c
for st in (0,pk[1],pk[2]):
  for name,f in (('L-rel',lambda n,L,s:2*np.pi*(14*n/L+s*n*n/(2*L*L))),('N80',lambda n,L,s:2*np.pi*(14*n/80+s*n*n/(2*80*L))),('N80b',lambda n,L,s:2*np.pi*(14*n/80+s*n*n/(2*80*80)))):
    best=min((fit(p[st:st+m],f(np.arange(m),L,s))[0],L,s) for m in (79,) for L in range(79,98) for s in range(-16,17))
    print(st,name,best, np.round(fit(p[st:st+79],f(np.arange(79),best[1],best[2]))[1]))
