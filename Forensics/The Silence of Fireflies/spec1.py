# Plain spectrogram of one file/time range: spec1.py N t0 t1 -> work/s1.png
import wave, numpy as np, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import stft
N=int(sys.argv[1]); t0=float(sys.argv[2]); t1=float(sys.argv[3])
w=wave.open(f"work/zip/Transmission_0{N}.wav"); x=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float)
x=x[int(t0*24000):int(t1*24000)]
f,t,Z=stft(x,fs=24000,nperseg=2048,noverlap=1792)
S=20*np.log10(np.abs(Z)+1e-3)
plt.figure(figsize=(18,8)); plt.imshow(S,aspect='auto',origin='lower',extent=[t0,t1,0,12000],cmap='viridis',vmin=0,vmax=80)
plt.colorbar(); plt.savefig('work/s1.png',dpi=60)
