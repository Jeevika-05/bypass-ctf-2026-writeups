# Render spectrograms (2-8.5 kHz band) of the three fragments, optionally flipped/concatenated
import wave, numpy as np, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import stft
xs=[]
for i in (1,2,3):
    w=wave.open(f"work/zip/Transmission_0{i}.wav")
    xs.append(np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float))
def spec(x):
    f,t,Z=stft(x,fs=24000,nperseg=512,noverlap=448)
    m=(f>=2000)&(f<=8600)
    return f[m],t,20*np.log10(np.abs(Z[m])+1)
for name,flip in (("norm",False),("flipv",True)):
    fig,ax=plt.subplots(3,1,figsize=(18,12))
    for k,x in enumerate(xs):
        f,t,S=spec(x)
        if flip: S=S[::-1]
        ax[k].imshow(S,aspect='auto',origin='lower',cmap='gray_r',vmin=20,vmax=70,extent=[0,t[-1],f[0],f[-1]])
    plt.tight_layout(); plt.savefig(f'work/spec_{name}.png',dpi=65); plt.close()
