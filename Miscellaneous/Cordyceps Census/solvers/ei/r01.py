import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(__file__),'..'))
from lib import *
d,e=load(1)
cal=e['calibration.json']; A=e['instrument-a.json']; B=e['instrument-b.json']
pairs=cal['feature_pairs']; need=len(pairs)-cal['feature_pair_faults']
cands=[[j for j in range(8) if sum(p['sensor_b'][i]==p['canonical'][j] for p in pairs)>=need] for i in range(8)]
print(cands); perm=[c[0] for c in cands]; assert all(len(c)==1 for c in cands)
q=cal['quantum']; g=cal['gain_calibration']
gb=[(a,b) for a in cal['gain_options'] for b in range(cal['bias_bounds'][0],cal['bias_bounds'][1]+1)
    if sum((a*r['level']+b)//q*q!=r['reading'] for r in g)==cal['gain_faults']]
print('gain,bias',gb)
XA=np.array([[1]+r['features'] for r in A['rows']]); yA=np.array([r['reading'] for r in A['rows']])
XB=[]
for r in B['rows']:
    x=[0]*8
    for i,j in enumerate(perm): x[j]=r['features'][i]
    XB.append([1]+x)
XB=np.array(XB); yB=np.array([r['reading'] for r in B['rows']])
random.seed(1); seen=set(); found=[]
for it in range(200000):
    S=random.sample(range(len(yA)),9)
    try: c=np.linalg.solve(XA[S],yA[S])
    except np.linalg.LinAlgError: continue
    ci=np.rint(c).astype(int)
    if np.abs(c-ci).max()>1e-6 or np.abs(ci).max()>27 or tuple(ci) in seen: continue
    seen.add(tuple(ci))
    ra=XA@ci!=yA
    for a,b in gb:
        rb=(a*(XB@ci)+b)//q*q!=yB
        print('model',list(ci),a,b,'rejA',ra.sum(),'rejB',rb.sum())
        if ra.sum()==A['bad_count'] and rb.sum()==B['bad_count']: found.append((ci,a,b,ra,rb))
assert len(found)==1
ci,a,b,ra,rb=found[0]
ids=sorted([r['id'] for r,x in zip(A['rows'],ra) if x]+[r['id'] for r,x in zip(B['rows'],rb) if x])
j=lambda v:','.join(str(int(x)) for x in v)
save(1,'%s|%s|%d,%d|%s'%(j(ci),j(perm),a,b,','.join(ids)))
