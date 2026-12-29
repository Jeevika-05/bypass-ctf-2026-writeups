import json,itertools,zlib,random
import numpy as np
# ---- part 1: postfix scriptorium
d=json.loads(open('rec01_1.json','rb').read())[0]['json']
OPS=['ADD','SUB','MUL','XOR','ROL','MIX']
f={'ADD':lambda a,b:(a+b)&255,'SUB':lambda a,b:(a-b)&255,'MUL':lambda a,b:(a*b)&255,'XOR':lambda a,b:a^b,
   'ROL':lambda a,b:((a<<(b%8))|(a>>(8-b%8)))&255 if b%8 else a,'MIX':lambda a,b:(3*a+5*b)&255}
def ev(expr,m):
    st=[]
    for t in expr:
        if isinstance(t,str):
            b=st.pop();a=st.pop();st.append(f[m[t]](a,b))
        else: st.append(t)
    assert len(st)==1;return st[0]
best=[]
for perm in itertools.permutations(OPS):
    m=dict(zip(d['operators'],perm))
    ok=sum(ev(c['expression'],m)==c['result'] for c in d['calibration'])
    best.append((ok,perm))
best.sort(reverse=True);print(best[:3],len(d['calibration']))
ok,perm=best[0];assert ok==len(d['calibration'])-d['faults'] and best[1][0]<ok
m=dict(zip(d['operators'],perm))
msg=bytes(ev(e,m) for e in d['program']);print(msg,zlib.crc32(msg)==d['crc32'])
a1=msg.decode()+'|'+','.join('%s:%s'%(t,m[t]) for t in sorted(m))
print(a1)
# ---- part 2: resonance kernel
dd=json.loads(open('rec01_2.json','rb').read())
cal=[e['json'] for e in dd if e['name']=='impulse-calibration.json'][0];ring=[e['json'] for e in dd if e['name']=='shuffled-ring.json'][0]
T=cal['trials'];random.seed(1);sol=None
lo,hi=cal['coefficient_range'];blo,bhi=cal['bias_range']
for _ in range(200000):
    sub=random.sample(T,9)
    A=np.array([s[0][1:]+[1] for s,_ in [(t,0) for t in sub]],float)  # unknown c1..c8,bias (c0=1)
    y=np.array([t[1]-t[0][0] for t in sub],float)
    try: x=np.linalg.solve(A,y)
    except np.linalg.LinAlgError: continue
    r=np.rint(x)
    if np.abs(x-r).max()>1e-6: continue
    c=[1]+[int(v) for v in r[:8]];b=int(r[8])
    if any(not lo<=v<=hi for v in c) or not blo<=b<=bhi: continue
    bad=sum(sum(ci*si for ci,si in zip(c,t[0]))+b!=t[1] for t in T)
    if bad==cal['faults']: sol=(c,b);break
print(sol);c,b=sol
hist=ring['history_oldest_first'];S=ring['samples'];N=len(S)
for r in range(N):
    y=S[r:]+S[:r]
    x=list(hist)
    for t in range(N):
        # y = b + sum_{i=0..8} c_i x[t-i]  where x_new=x[t]; need 8 history before
        xt=y[t]-b-sum(c[i]*x[-i] for i in range(1,9))
        x.append(xt)
    msg=x[8:]
    if all(0<=v<256 for v in msg):
        bs=bytes(msg)
        if zlib.crc32(bs)==ring['message_crc32']: print(r,bs);a2=bs.decode()+'|'+','.join(map(str,c+[b]));break
print(a2)
open('ans/1.txt','w').write(a1+'\n'+a2)
