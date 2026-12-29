exec(open('t.py').read().split('print(len(p)')[0])
import numpy as np
for L in [97]:
    T=p.reshape(32,L); R=r.reshape(-1,L)
    print([int(np.sqrt(((T-x)**2).mean(1).min())) for x in R])
    print([int(np.sqrt(((T-x)**2).mean(1)).argsort()[0]) for x in R])
    D=np.sqrt(((T[:,None]-T[None])**2).mean(2))+1e9*np.eye(32); print('closest pilot pair', D.min())
