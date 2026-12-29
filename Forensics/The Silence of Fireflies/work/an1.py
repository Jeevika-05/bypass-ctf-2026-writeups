import sys, wave, numpy as np
for i in (1,2,3):
    w=wave.open(f"work/zip/Transmission_0{i}.wav"); n=w.getnframes()
    x=np.frombuffer(w.readframes(n),dtype='<i2').astype(float)
    print(i,n,"min",x.min(),"max",x.max(),"rms",x.std())
    # nonzero extents
    nz=np.nonzero(x)[0]; print(" nonzero",nz[0],nz[-1],len(nz))
    # envelope per 0.25 s
    seg=24000//4
    print(" env",[int(np.abs(x[k:k+seg]).mean()) for k in range(0,n,seg)])
    X=np.abs(np.fft.rfft(x*np.hanning(n)))
    f=np.fft.rfftfreq(n,1/24000)
    top=np.argsort(X)[-10:][::-1]
    print(" peaks",[(round(f[t],1),int(X[t])) for t in top])
    print(" lsb ones frac",np.mean(x.astype(int)&1))
