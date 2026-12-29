# Lower line orientation variants of 10 s halves -> work/V_lower_<k>.png (normal, flip freq, flip time, rot180)
import wave, numpy as np, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import stft
xs=[]
for i in (1,2,3):
    w=wave.open(f"work/zip/Transmission_0{i}.wav"); xs.append(np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float))
x=np.concatenate(xs)
f,t,Z=stft(x,fs=24000,nperseg=1024,noverlap=896)
S=20*np.log10(np.abs(Z)+1e-3)
m=(f>=2200)&(f<=5000); I=S[m]; sel=(t<=20.3); I=I[:,sel]
W=I.shape[1]
fig,ax=plt.subplots(4,1,figsize=(18,12))
for a,(nm,im) in zip(ax,(('norm',I),('flipfreq',I[::-1]),('fliptime',I[:,::-1]),('rot180',I[::-1,::-1]))):
    a.imshow(im,aspect='auto',origin='lower',cmap='gray_r',vmin=0,vmax=45); a.set_title(nm)
plt.tight_layout(); plt.savefig('work/V_lower.png',dpi=55)
