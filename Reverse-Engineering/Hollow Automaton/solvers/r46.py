from lib import *
import wave,zlib
def choir():
    j=load(46,1,'receiver-card.json');A=j['alphabet']
    def rd(f):
        w=wave.open('work/rec/46/1/%s.wav'%f);x=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float).reshape(-1,2);return x[:,0]-x[:,1]
    pil=rd('pilot');nz=np.nonzero(np.abs(pil)>1)[0];runs=[[nz[0],nz[0]]]
    for i in nz[1:]:
        if i-runs[-1][1]>20:runs.append([i,i])
        else:runs[-1][1]=i
    ln=[b-a+1 for a,b in runs];print('runs',ln);assert len(ln)==2
    k0=sum(ln)/sum(j['nominal_pilot_samples']);x=rd('receiver');F=j['low_nominal_hz']+j['high_nominal_hz']
    for L in [(int(ln[0])+a,int(ln[1])+b) for a in (0,1,-1,2,-2) for b in (0,1,-1,2,-2)]:
        k=sum(L)/sum(j['nominal_pilot_samples']);t=np.arange(len(x))/8000
        C=np.array([np.concatenate([[0],np.cumsum(x*np.exp(-2j*np.pi*f/k*t))]) for f in F]);E=np.concatenate([[0],np.cumsum(x*x)])
        c=[]
        for first in (0,1):
            dur=np.array([L[(i+first)%2] for i in range(61)]);off=np.concatenate([[0],np.cumsum(dur)])
            for s in range(j['start_interval'][0],j['start_interval'][1]+1):
                b=s+off
                if b[-1]>len(x):break
                P=np.abs(C[:,b[1:]]-C[:,b[:-1]])**2;c.append((((P[:4].max(0)+P[4:].max(0))/((E[b[1:]]-E[b[:-1]]+1)*dur)).sum(),s,first,b,P))
        c.sort(key=lambda v:-v[0])
        for sc,s,first,b,P in c[:30]:
            out=''.join(A[int(P[:4,i].argmax())*8+int(P[4:,i].argmax())] for i in range(61));msg=out[6:-7]
            crc=zlib.crc32(msg.encode());cr=''.join(A[(crc>>(5*q))&31] for q in range(6,-1,-1))
            if out[:6]==j['sync'] and cr==out[-7:]:return msg
        print('no',L,k0,c[0][1],out)
def ghost():
    j=load(46,2,'samples.json');R=j['rows'];p=1000003;B=j['bound'];need=len(R)-j['corrupt_rows'];y=[r['output'] for r in R];rnd=np.random.default_rng(1)
    As={pr:np.array([[1]+r['features']+[r['features'][pr[0]]*r['features'][pr[1]]] for r in R]) for pr in itertools.combinations(range(6),2)}
    Y=np.array(y)
    for t in range(3000):
        for pr,A in As.items():
            i=rnd.choice(len(R),8,replace=False)
            try:w=np.linalg.solve(A[i].astype(float),Y[i].astype(float))
            except np.linalg.LinAlgError:continue
            r=np.rint(w).astype(int)
            if np.abs(w-r).max()>1e-6 or np.abs(r).max()>B or r[7]==0:continue
            ok=A@r==Y
            if ok.sum()==need:
                bad=sorted(x['id'] for x,o in zip(R,ok) if not o)
                return '%d,%d|%s|%s'%(*pr,','.join(map(str,r)),','.join(bad))
a=choir();assert a;g=ghost();assert g;save(46,[a,g])
