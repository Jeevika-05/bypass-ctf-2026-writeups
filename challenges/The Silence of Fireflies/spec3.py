# Tight per-line renders: spec3.py upper|lower t0 t1 -> work/L_<name>_<t0>.png
import wave, numpy as np, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import stft
name=sys.argv[1]; t0=float(sys.argv[2]); t1=float(sys.argv[3])
lo,hi={'upper':(5300,8300),'lower':(2200,5000)}[name]
xs=[]
for i in (1,2,3):
    w=wave.open(f"work/zip/Transmission_0{i}.wav"); xs.append(np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float))
x=np.concatenate(xs)
f,t,Z=stft(x,fs=24000,nperseg=1024,noverlap=896)
S=20*np.log10(np.abs(Z)+1e-3); m=(f>=lo)&(f<=hi); sel=(t>=t0)&(t<=t1)
plt.figure(figsize=(16,4.2)); plt.imshow(S[m][:,sel],aspect='auto',origin='lower',extent=[t0,t1,lo,hi],cmap='gray_r',vmin=0,vmax=45)
plt.xticks(np.arange(np.ceil(t0),t1,0.5)); plt.tight_layout(); plt.savefig(f'work/L_{name}_{int(t0)}.png',dpi=60); plt.close()
