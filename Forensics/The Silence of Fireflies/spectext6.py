# Per-line gamma warp sweep on fragment 1: image row u=(f-lo)/(hi-lo) -> u**g
import wave, numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import stft
w=wave.open("work/zip/Transmission_01.wav"); x=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float)
f,t,Z=stft(x,fs=24000,nperseg=1024,noverlap=960)
S=20*np.log10(np.abs(Z)+1)
gs=[0.4,0.6,1.0,1.7,2.5]
fig,ax=plt.subplots(len(gs),2,figsize=(20,3.2*len(gs)))
for j,(lo,hi) in enumerate([(5400,8100),(2200,5050)]):
    for i,g in enumerate(gs):
        u=np.linspace(0,1,200); fr=lo+(hi-lo)*u**g
        im=np.array([np.interp(fr,f,S[:,k]) for k in range(S.shape[1])]).T
        ax[i,j].imshow(im,aspect='auto',origin='lower',cmap='gray_r',vmin=20,vmax=70); ax[i,j].set_title(f"{'upper' if j==0 else 'lower'} g={g}")
plt.tight_layout(); plt.savefig('work/gamma.png',dpi=50)
