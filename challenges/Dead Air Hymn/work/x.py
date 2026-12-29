exec(open('t.py').read().split('print(len(p)')[0])
import numpy as np
L=97; n=np.arange(L)
def best(x):
    out=[]
    for s in range(-16,17):
        ph=2*np.pi*(14*n/L+s*n*n/(2*L*L)); A=np.c_[np.cos(ph),np.sin(ph)]
        c=np.linalg.lstsq(A,x,rcond=None)[0]; out.append((int(np.sqrt(((x-A@c)**2).mean())),s,int(np.degrees(np.arctan2(c[1],c[0]))),int(np.hypot(*c))))
    return sorted(out)[:2]
for name,sig in (('P',p),('R',r)):
    for k in range(10): print(name,k,best(sig[k*L:(k+1)*L]))
