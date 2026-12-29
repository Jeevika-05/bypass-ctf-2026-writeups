import wave, numpy as np
from scipy.signal import hilbert
for i in (1,2,3):
    w=wave.open(f"work/zip/Transmission_0{i}.wav"); n=w.getnframes()
    x=np.frombuffer(w.readframes(n),dtype='<i2').astype(float)
    t=np.arange(n)/24000
    z=x*np.exp(-2j*np.pi*700*t)
    # lowpass by moving average of 240 samples (10ms)
    k=240
    c=np.convolve(z,np.ones(k)/k,mode='same')
    amp=np.abs(c)*2; ph=np.unwrap(np.angle(c))
    print(i,"amp every 0.1s",[int(amp[j]) for j in range(0,n,2400)][:100])
    print(i,"phase diff/0.1s",[round(ph[j]/np.pi,2) for j in range(0,n,2400)][:60])
