# High-res clean crops: line (upper|lower), chunk k of n over concatenated 29 s
import wave, numpy as np, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import stft
from scipy.ndimage import gaussian_filter
xs=[]
for i in (1,2,3):
    w=wave.open(f"work/zip/Transmission_0{i}.wav"); xs.append(np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float))
x=np.concatenate(xs)
f,t,Z=stft(x,fs=24000,nperseg=1024,noverlap=896)
P=np.abs(Z)
bands={'upper':(5400,8100),'lower':(2200,5050)}
for name,(lo,hi) in bands.items():
    m=(f>=lo)&(f<=hi); I=gaussian_filter(P[m],(1.0,2.0)); 
    I=np.log(I+1); thr=np.percentile(I,65); B=(I>thr)
    W=B.shape[1]; n=4; c=W//n
    fig,ax=plt.subplots(n,1,figsize=(16,3.0*n))
    for k in range(n):
        ax[k].imshow(B[:,k*c:(k+1)*c],aspect='auto',origin='lower',cmap='gray_r'); ax[k].set_title(f"{name} {k*29.2/n:.1f}-{(k+1)*29.2/n:.1f}s")
    plt.tight_layout(); plt.savefig(f'work/crop_{name}.png',dpi=55); plt.close()
