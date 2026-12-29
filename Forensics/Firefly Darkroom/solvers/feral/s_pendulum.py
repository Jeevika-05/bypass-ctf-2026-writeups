import numpy as np
from collections import Counter
def solve(d):
    imp=d['impulses']; T=len(imp); (x0l,x0h)=d['initial_x_bounds']; (v0l,v0h)=d['initial_v_bounds']
    X0,V0=np.meshgrid(np.arange(x0l,x0h+1),np.arange(v0l,v0h+1),indexing='ij'); X0=X0.ravel(); V0=V0.ravel()
    fin=d['final_position']; sols=[]
    for dv in range(d['divisors'][0],d['divisors'][1]+1):
        x=X0.copy(); v=V0.copy(); traj=[]
        for t in range(T):
            v=v+imp[t]-np.floor_divide(x,dv); x=x+v; traj.append(x.copy())
        traj=np.array(traj)   # T x N
        idx=np.flatnonzero((x==fin)&(v>=d['final_velocity_bounds'][0])&(v<=d['final_velocity_bounds'][1]))
        for i in idx:
            xs=traj[:,i]
            for k in range(d['clock_shifts'][0],d['clock_shifts'][1]+1):
                for g in d['gain_options']:
                    c=Counter(); ok=0
                    for r in d['readings']:
                        pt=r['tick']+k
                        if 0<=pt<T: c[r['sensor']-g*int(xs[pt])]+=1
                    if not c: continue
                    b,cnt=c.most_common(1)[0]
                    if cnt>=len(d['readings'])-d['corrupt_count'] and d['bias_bounds'][0]<=b<=d['bias_bounds'][1]:
                        bad=sorted(r['tick'] for r in d['readings'] if not (0<=r['tick']+k<T) or g*int(xs[r['tick']+k])+b!=r['sensor'])
                        sols.append((int(X0[i]),int(V0[i]),dv,int(v[i]),k,g,b,bad))
    print('solutions',len(sols)); assert len(sols)==1
    s=sols[0]; return '%d,%d,%d,%d,%d,%d,%d|%s'%(*s[:7],','.join(map(str,s[7])))
