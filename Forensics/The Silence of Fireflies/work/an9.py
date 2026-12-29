import wave, numpy as np
from scipy.signal import butter, sosfiltfilt
for i in (1,):
    w=wave.open(f"work/zip/Transmission_0{i}.wav"); x=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float)
    for lo,hi in ((2300,4700),(5600,7800),(300,1000),(8000,12000)):
        sos=butter(6,[lo,hi],btype='band',fs=24000,output='sos'); y=sosfiltfilt(sos,x)
        env=np.sqrt(np.convolve(y*y,np.ones(240)/240,mode='same'))
        e=env[120::240]  # 10ms
        print(lo,hi,"rms",int(y.std()),"env pct",[int(np.percentile(e,p)) for p in (5,25,50,75,95)])
        print("  ",[int(v) for v in e[:120]])
