import wave, numpy as np
for i in (1,2,3):
    w=wave.open(f"work/zip/Transmission_0{i}.wav"); n=w.getnframes()
    x=np.frombuffer(w.readframes(n),dtype='<i2').astype(float)
    t=np.arange(n)/24000
    # fit amplitude/phase of 700 Hz per 5ms window and subtract
    y=x.copy()
    z=x*np.exp(-2j*np.pi*700*t)
    k=120
    res=np.zeros(n)
    for s in range(0,n-k+1,k):
        seg=x[s:s+k]; tt=t[s:s+k]
        A=np.stack([np.cos(2*np.pi*700*tt),np.sin(2*np.pi*700*tt)],1)
        c,*_=np.linalg.lstsq(A,seg,rcond=None)
        res[s:s+k]=seg-A@c
    print(i,"residual rms",res.std(),"max",abs(res).max())
    X=np.abs(np.fft.rfft(res*np.hanning(n))); f=np.fft.rfftfreq(n,1/24000)
    top=np.argsort(X)[-12:][::-1]; print(" resid peaks",[(round(f[j],1),int(X[j])) for j in top])
    # gaps: samples where on-off envelope off
    amp=np.abs(np.convolve(z,np.ones(120)/120,mode='same'))*2
    off=amp<500
    print(" off samples",off.sum(),"abs mean in off",abs(x[off]).mean() if off.any() else None, "max",abs(x[off]).max())
    np.save(f"work/res{i}.npy",res)
