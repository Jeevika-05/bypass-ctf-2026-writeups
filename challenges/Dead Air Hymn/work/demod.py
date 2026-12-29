import wave, numpy as np, pickle
from scipy.signal import resample_poly
w = wave.open('Dead_Air_Hymn.wav')
x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1,2).astype(float)
seps,blocks=pickle.load(open('blocks.pkl','rb'))
F=[697,770,852,941,1209,1336,1477,1633]; K=['123A','456B','789C','*0#D']
out=[]
for bi,(a,b) in enumerate(blocks):
    y=resample_poly(x[a:b],40,41,axis=0); N=len(y); M=round(N/120); n=np.arange(N)
    assert abs(N-M*120)<=1, (bi,N)
    y=np.vstack([y,np.zeros((max(0,M*120-N),2))])[:M*120]; N=len(y); n=np.arange(N)
    basis=np.exp(-2j*np.pi*np.outer(F,n)/8000)
    cum=[np.concatenate([np.zeros((8,1)),np.cumsum(basis*y[:,c],axis=1)],axis=1) for c in range(2)]
    def P(c,i,L): return np.abs(cum[c][:,(i+L)*120]-cum[c][:,i*120])**2/(L*120)
    best=[0]+[-1e30]*M; back=[None]*(M+1)
    for j in range(1,M+1):
        for L in (4,5):
            i=j-L
            if i<0 or best[i]<-1e29: continue
            s=sum(P(c,i,L)[:4].max()+P(c,i,L)[4:].max() for c in range(2))
            if best[i]+s>best[j]: best[j]=best[i]+s; back[j]=(i,L)
    j=M; segs=[]
    while j>0:
        i,L=back[j]; segs.append((i,L)); j=i
    segs=segs[::-1]
    res=[]
    for i,L in segs:
        ks=[];ms=[]
        for c in range(2):
            v=P(c,i,L); r=np.argmax(v[:4]); cc=np.argmax(v[4:]); ks.append(K[r][cc])
            a_=np.sqrt(v*4/(L*120))  # tone amplitude
            sr=np.sort(a_[:4]); sc=np.sort(a_[4:]); ms.append((float(sr[-1]),float(sc[-1]),float(sr[-2]),float(sc[-2]), v))
        res.append((L*120,ks,ms))
    out.append(res)
    print(bi,N,len(res),'disagree',sum(r[1][0]!=r[1][1] for r in res))
    for c in range(2): print(' ch%d '%c+''.join(r[1][c] for r in res))
    print(' len '+''.join('6' if r[0]==600 else '4' for r in res))
pickle.dump(out,open('syms.pkl','wb'))
