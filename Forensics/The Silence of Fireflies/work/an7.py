import wave, numpy as np
from scipy.signal import stft
w=wave.open("work/zip/Transmission_01.wav"); x=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float)
f,t,Z=stft(x,fs=24000,nperseg=1024,noverlap=896)
P=np.abs(Z)
for lo,hi in ((5400,8100),(2200,5050),(100,200),(9000,11000)):
    m=(f>=lo)&(f<=hi); v=np.log10(P[m].ravel()+1)
    h,e=np.histogram(v,bins=20); print(lo,hi,[int(a) for a in h],[round(a,1) for a in e[::4]])
