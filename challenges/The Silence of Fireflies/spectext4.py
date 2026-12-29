# Concatenate fragments 01+02+03 in time, render 2-8.6 kHz band, in 3 stacked chunks (so glyphs are bigger)
import wave, numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import stft
xs=[]
for i in (1,2,3):
    w=wave.open(f"work/zip/Transmission_0{i}.wav")
    xs.append(np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float))
x=np.concatenate(xs)
f,t,Z=stft(x,fs=24000,nperseg=512,noverlap=480)
m=(f>=2000)&(f<=8600); S=20*np.log10(np.abs(Z[m])+1)
np.save('work/S_concat.npy',S)
W=S.shape[1]; c=W//3
fig,ax=plt.subplots(3,1,figsize=(18,12))
for k in range(3):
    ax[k].imshow(S[:,k*c:(k+1)*c],aspect='auto',origin='lower',cmap='gray_r',vmin=20,vmax=70)
plt.tight_layout(); plt.savefig('work/concat.png',dpi=60)
