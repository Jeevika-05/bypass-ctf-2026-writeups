import sys,os,zlib; sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
from lib import *
d,e=load(6); cal=e['impulse-calibration.json']; ring=e['shuffled-ring.json']
X=np.array([t[0] for t in cal['trials']]); y=np.array([t[1] for t in cal['trials']])
assert cal['kernel_length']==9
M=np.column_stack([X[:,1:],np.ones(len(y))]); z=y-X[:,0]
random.seed(1); sol=None
for it in range(100000):
    S=random.sample(range(len(y)),9)
    try: c=np.linalg.solve(M[S],z[S])
    except np.linalg.LinAlgError: continue
    ci=np.rint(c).astype(int)
    if np.abs(c-ci).max()<1e-6 and (M@ci!=z).sum()==cal['faults']: sol=ci; break
k=[1]+[int(v) for v in sol[:8]]; bias=int(sol[8]); print(k,bias)
sm=ring['samples']; hist=ring['history_oldest_first']; found=[]
for r in range(len(sm)):
    s=sm[r:]+sm[:r]; x=list(hist)
    for v in s:
        x.append(v-bias-sum(k[j]*x[-j] for j in range(1,9)))
    m=x[len(hist):]
    if all(0<=v<128 for v in m) and zlib.crc32(bytes(m))==ring['message_crc32']: found.append(bytes(m).decode())
assert len(found)==1
save(6,found[0]+'|'+','.join(map(str,k+[bias])))
