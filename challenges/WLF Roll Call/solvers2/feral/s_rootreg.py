import numpy as np, hashlib
def solve(d):
    p=d['p']; c=d['coefficients']; x=np.arange(p,dtype=np.int64); v=np.zeros(p,dtype=np.int64)
    for a in reversed(c): v=(v*x+a)%p
    roots=np.flatnonzero(v==0).tolist(); print(len(roots)); ans=','.join(map(str,roots))
    print(hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']); return ans
