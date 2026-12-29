import wave, numpy as np, pickle
w = wave.open('Dead_Air_Hymn.wav')
x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1,2).astype(float)
F=[697,770,852,941,1209,1336,1477,1633]; K=['123A','456B','789C','*0#D']
N=len(x); n=np.arange(N)
cum=np.zeros((2,8,N+1),complex)
for c in range(2):
    for i,f in enumerate(F):
        cum[c,i,1:]=np.cumsum(x[:,c]*np.exp(-2j*np.pi*f*n/8000))
h=10; M=N//h
def seg_scores(L):  # per start position
    s=np.arange(0,N-L+1,h)
    P=np.abs(cum[:,:,s+L]-cum[:,:,s])**2/L*2   # ch,tone,pos
    return P
Ls=[480,600]
P={L:seg_scores(L) for L in Ls}
S={L:(P[L][:,:4].max(1)+P[L][:,4:].max(1)).sum(0) for L in Ls}
best=np.full(M+1,-1e30); best[0]=0; back=[None]*(M+1)
pen=0
for i in range(M+1):
    if i>0 and best[i-1]>best[i]: best[i]=best[i-1]; back[i]=(i-1,None)
    for L in Ls:
        j=i+L//h
        if j<=M and i<len(S[L]):
            v=best[i]+S[L][i]-pen
            if v>best[j]: best[j]=v; back[j]=(i,L)
i=M; segs=[]
while i>0:
    p,L=back[i]
    if L: segs.append((p*h,L))
    i=p
segs=segs[::-1]
out=[]
for s,L in segs:
    k=[]; q=[]
    for c in range(2):
        v=P[L][c,:,s//h]; r=np.argmax(v[:4]); cc=np.argmax(v[4:])
        k.append(K[r][cc]); sv=np.sort(v[:4]); sc=np.sort(v[4:])
        q.append((v, min(sv[-1]/sv[-2], sc[-1]/sc[-2])))
    out.append((s,L,k[0],k[1],q[0],q[1]))
pickle.dump(out,open('segs.pkl','wb'))
print(len(out))
gaps=[(a[0]+a[1],b[0]-a[0]-a[1]) for a,b in zip(out,out[1:]) if b[0]!=a[0]+a[1]]
print('first',out[0][0],'gaps',len(gaps),gaps[:40])
print('disagree',sum(o[2]!=o[3] for o in out))
for c in (2,3): print(''.join(o[c] for o in out)); print()
print(''.join('5' if o[1]==600 else '4' for o in out))
