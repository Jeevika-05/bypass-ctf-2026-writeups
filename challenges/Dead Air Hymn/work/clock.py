import wave, numpy as np, pickle
w = wave.open('Dead_Air_Hymn.wav')
x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1,2).astype(float)
seps,blocks=pickle.load(open('blocks.pkl','rb'))
N=len(x); n=np.arange(N)
F=[697,770,852,941,1209,1336,1477,1633]; K=['123A','456B','789C','*0#D']
cum=np.zeros((2,8,N+1),complex)
for c in range(2):
    for i,f in enumerate(F):
        cum[c,i,1:]=np.cumsum(x[:,c]*np.exp(-2j*np.pi*f*n/8000))
def E(c,a,b): return np.abs(cum[c,:,b]-cum[c,:,a])
def key(v): return K[np.argmax(v[:4])][np.argmax(v[4:])]
W=160
for bi,(a,b) in enumerate(blocks):
    t=np.arange(a+W,b-W)
    d=sum(((np.abs(cum[c][:,t+W]-cum[c][:,t])-np.abs(cum[c][:,t]-cum[c][:,t-W]))**2).sum(0) for c in range(2))
    d=d-d.mean()
    P=np.arange(400,680,.25)
    z=np.array([np.dot(d,np.exp(-2j*np.pi*(t-a)/p)) for p in P])
    o=np.argsort(-np.abs(z))
    best=[]
    for i in o:
        if all(abs(P[i]-q[0])>8 for q in best): best.append((P[i],abs(z[i])/len(t),(-np.angle(z[i])/(2*np.pi))%1*P[i]))
        if len(best)==3: break
    print(bi,b-a,[(float(p),int(m),int(ph),round(float((b-a)/p),2)) for p,m,ph in best])
a,b=blocks[0]
for c in range(2):
    print(''.join(key(E(c,int(a+615*k+60),int(a+615*(k+1)-60))) for k in range(16)))
for k in range(4):
    s,e=int(a+615*k+60),int(a+615*(k+1)-60)
    print(k,s,e,key(E(0,s,e)),E(0,s,e).round(-3).astype(int).tolist())
