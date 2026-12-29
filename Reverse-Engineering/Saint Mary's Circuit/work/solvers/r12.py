import json,zlib,itertools
import numpy as np
# ---- part 1: conv code
d=json.loads(open('rec12_1.json','rb').read())
cap=[e['json'] for e in d if e['name']=='capture.json'][0];kn=[e['json'] for e in d if e['name']=='known-experiments.json'][0]
par=lambda v: bin(v).count('1')&1
best=[]
for ch in range(3):
    sc=[]
    for mask in range(1,32):
        for pol in (0,1):
            err=0
            for t in kn['training']:
                h=0
                for bi,b in enumerate(int(c) for c in t['input']):
                    x=(h<<1)|b;h=x&15
                    err+=(par(x&mask)^pol)!=int(t['output'][3*bi+ch])
            sc.append((err,mask,pol))
    sc.sort();print(ch,sc[:2]);best.append(sc[0])
masks=[b[1] for b in best];pols=[b[2] for b in best]
rx=[int(c) for c in cap['encoded']];n=len(rx)//3;INF=10**9
cost=[0]+[INF]*15;back=[]
for i in range(n):
    r=rx[3*i:3*i+3];nc=[INF]*16;bk=[None]*16
    for h in range(16):
        if cost[h]>=INF: continue
        for b in (0,1):
            x=(h<<1)|b;nh=x&15
            dd=sum((par(x&m)^p)!=rr for m,p,rr in zip(masks,pols,r))
            if cost[h]+dd<nc[nh]: nc[nh]=cost[h]+dd;bk[nh]=(h,b)
    cost=nc;back.append(bk)
s=0;bits=[]
for bk in reversed(back): h,b=bk[s];bits.append(b);s=h
bits=bits[::-1];assert bits[-4:]==[0,0,0,0];bits=bits[:-4]
bs=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,len(bits),8))
msg,crc=bs[:-4],int.from_bytes(bs[-4:],'big');print(len(bs),zlib.crc32(msg)==crc)
a1=msg.decode()+'|'+','.join(map(str,masks))+'|'+''.join(map(str,pols));print(a1)
# ---- part 2: pendulum
s2=json.loads(open('rec12_2.json','rb').read())[0]['json']
imp=s2['impulses'];N=len(imp)
x0r=np.arange(s2['initial_x_bounds'][0],s2['initial_x_bounds'][1]+1);v0r=np.arange(s2['initial_v_bounds'][0],s2['initial_v_bounds'][1]+1);dr=np.arange(s2['divisors'][0],s2['divisors'][1]+1)
X0,V0,D=np.meshgrid(x0r,v0r,dr,indexing='ij');X0=X0.ravel().astype(np.int64);V0=V0.ravel().astype(np.int64);D=D.ravel().astype(np.int64)
x=X0.copy();v=V0.copy();traj=[]
for t in range(N):
    v=v+imp[t]-np.floor_divide(x,D);x=x+v
final=s2['final_position']
idx=np.where((x==final)&(v>=s2['final_velocity_bounds'][0])&(v<=s2['final_velocity_bounds'][1]))[0];print('cands',len(idx))
R=s2['readings'];res=[]
for i in idx:
    xx,vv,dv=int(X0[i]),int(V0[i]),int(D[i]);xs=[];x_=xx;v_=vv
    for t in range(N): v_=v_+imp[t]-(x_//dv);x_=x_+v_;xs.append(x_)
    fv=v_
    for k in range(s2['clock_shifts'][0],s2['clock_shifts'][1]+1):
        for g in s2['gain_options']:
            c=__import__('collections').Counter()
            for r in R:
                tt=r['tick']+k
                if 0<=tt<N: c[r['sensor']-g*xs[tt]]+=1
            b,cnt=c.most_common(1)[0]
            if cnt>=len(R)-s2['corrupt_count'] and s2['bias_bounds'][0]<=b<=s2['bias_bounds'][1]:
                bad=sorted(r['tick'] for r in R if not(0<=r['tick']+k<N) or r['sensor']-g*xs[r['tick']+k]!=b)
                res.append((xx,vv,dv,fv,k,g,b,bad))
print(res)
xx,vv,dv,fv,k,g,b,bad=res[0]
a2='%d,%d,%d,%d,%d,%d,%d|%s'%(xx,vv,dv,fv,k,g,b,','.join(map(str,bad)));print(a2)
open('ans/12.txt','w').write(a1+'\n'+a2)
