import numpy as np, wave
from scipy.signal import stft
w=wave.open("work/zip/Transmission_01.wav"); x=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float)
f,t,Z=stft(x,fs=24000,nperseg=1024,noverlap=768)
P=np.abs(Z)**2
prof=P.mean(1)
for lo in range(0,12000,250):
    m=(f>=lo)&(f<lo+250); print(lo, f"{10*np.log10(prof[m].mean()+1e-9):6.1f}")
