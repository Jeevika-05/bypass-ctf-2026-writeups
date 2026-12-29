import wave, numpy as np
for i in (1,2,3):
    w=wave.open(f"work/zip/Transmission_0{i}.wav"); n=w.getnframes()
    x=np.frombuffer(w.readframes(n),dtype='<i2').astype(float)
    t=np.arange(n)/24000
    z=x*np.exp(-2j*np.pi*700*t)
    k=120
    c=np.convolve(z,np.ones(k)/k,mode='same')
    amp=np.abs(c)*2
    # sample every 120 samples (5ms)
    a=amp[60::120]
    lv=np.digitize(a,[4000,13000])  # 0 off, 1 half, 2 full
    # run-length
    runs=[];cur=lv[0];cnt=1
    for v in lv[1:]:
        if v==cur: cnt+=1
        else: runs.append((int(cur),cnt));cur=v;cnt=1
    runs.append((int(cur),cnt))
    print(i,len(runs));print(runs[:80])
