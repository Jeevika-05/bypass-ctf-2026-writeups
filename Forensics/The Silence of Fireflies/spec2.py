# Concatenate 3 fragments, render 2-8.5 kHz band in overlapping 6.5 s chunks -> work/c_K.png
import wave, numpy as np, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import stft
xs=[]
for i in (1,2,3):
    w=wave.open(f"work/zip/Transmission_0{i}.wav"); xs.append(np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float))
x=np.concatenate(xs); T=len(x)/24000
f,t,Z=stft(x,fs=24000,nperseg=1024,noverlap=768)
S=20*np.log10(np.abs(Z)+1e-3); m=(f>=2000)&(f<=8500)
step=6.0; k=0; a=0.0
while a<T:
    b=min(a+7.0,T); sel=(t>=a)&(t<=b)
    plt.figure(figsize=(14,5)); plt.imshow(S[m][:,sel],aspect='auto',origin='lower',extent=[a,b,2000,8500],cmap='gray_r',vmin=0,vmax=45)
    plt.title(f"{a:.1f}-{b:.1f}s"); plt.tight_layout(); plt.savefig(f'work/c_{k}.png',dpi=60); plt.close(); k+=1; a+=step
print(k)
