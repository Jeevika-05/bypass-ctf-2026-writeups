from lib import *
import zlib
def carrier():
    j=load(11,1,'receiver.json')
    x=np.frombuffer(open('work/rec/11/1/capture.i16','rb').read(),'<i2').astype(float)
    pil=np.frombuffer(open('work/rec/11/1/pilot.i16','rb').read(),'<i2')
    nbits=len(j['sync'])+j['payload_bytes']*2*7
    def durs(b,p,n):return np.array([b+((i+1)%p==0) for i in range(n)])
    fit=[]
    for b in j['base_candidates']:
        for p in j['extra_period_candidates']:
            d=durs(b,p,len(pil))
            s=np.repeat([1 if i%2==0 else -1 for i in range(len(d))],d)[:len(pil)]
            if np.array_equal(np.sign(pil),s):fit.append((b,p))
    print('timing',fit);b,p=fit[0]
    codes=j['chip_candidates'];d=durs(b,p,31*nbits);ends=np.cumsum(d);st=ends-d
    sync=np.array([1 if c=='1' else -1 for c in j['sync']])
    T=[np.repeat(np.outer(sync,c).ravel(),d[:31*16]) for c in codes]
    a,z=j['start_interval']
    res=sorted(((abs(np.dot(x[s:s+len(t)],t)),s,i,np.sign(np.dot(x[s:s+len(t)],t))) for i,t in enumerate(T) for s in range(a,z+1)),reverse=True)
    seen=[];out=None
    for sc,s,i,pol in res:
        if any(abs(s-s2)<8 and i==i2 for s2,i2 in seen):continue
        seen.append((s,i))
        if len(seen)>6:break
        if s+ends[-1]>len(x):continue
        c=np.array(codes[i])
        bits=[]
        for k in range(nbits):
            seg=range(31*k,31*k+31)
            v=sum(c[n-31*k]*x[s+st[n]:s+ends[n]].sum() for n in seg)
            bits.append(int(v*pol>0))
        pay=bits[16:];n=len(pay)//7;nib=[]
        for w in range(n):
            cw=[pay[q*n+w] for q in range(7)]
            syn=0
            for pos,bt in enumerate(cw,1):
                if bt:syn^=pos
            if syn:cw[syn-1]^=1
            nib.append(cw[2]*8+cw[4]*4+cw[5]*2+cw[6])
        m=bytes(nib[q]<<4|nib[q+1] for q in range(0,n,2))
        ok=zlib.crc32(m[:32])==int.from_bytes(m[32:],'big')
        print(sc,s,i,ok,m[:32])
        if ok:out=m[:32].decode()
    return out
def pend():
    j=load(11,2,'sensor.json');imp=j['impulses'];fp=j['final_position'];R=j['readings'];res=[]
    lo,hi=j['final_velocity_bounds']
    for d in range(j['divisors'][0],j['divisors'][1]+1):
        for fv in range(lo,hi+1):
            x,v=fp,fv;pos=[0]*len(imp)
            for t in range(len(imp)-1,-1,-1):
                pos[t]=x;x-=v;v=v-imp[t]+x//d
            if not(j['initial_x_bounds'][0]<=x<=j['initial_x_bounds'][1] and j['initial_v_bounds'][0]<=v<=j['initial_v_bounds'][1]):continue
            for k in range(j['clock_shifts'][0],j['clock_shifts'][1]+1):
                if not all(0<=r['tick']+k<len(imp) for r in R):continue
                for g in j['gain_options']:
                    bias,c=Counter(r['sensor']-g*pos[r['tick']+k] for r in R).most_common(1)[0]
                    if c>=len(R)-j['corrupt_count'] and j['bias_bounds'][0]<=bias<=j['bias_bounds'][1]:
                        bad=sorted(r['tick'] for r in R if r['sensor']!=g*pos[r['tick']+k]+bias)
                        res.append('%d,%d,%d,%d,%d,%d,%d|%s'%(x,v,d,fv,k,g,bias,','.join(map(str,bad))))
    print(res);assert len(res)==1;return res[0]
a=carrier();assert a;save(11,[a,pend()])
