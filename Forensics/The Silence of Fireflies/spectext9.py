# Upper/lower line, 8 chunks each, moderately smoothed grayscale, large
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
name=sys.argv[1]; lo,hi={'upper':(5400,8100),'lower':(2200,5050)}[name]
m=(f>=lo)&(f<=hi); I=gaussian_filter(np.log(P[m]+1),(1.2,3.0))
W=I.shape[1]; n=8; c=W//n
fig,ax=plt.subplots(4,2,figsize=(18,12))
for k in range(n):
    a=ax[k%4,k//4]; a.imshow(I[:,k*c:(k+1)*c],aspect='auto',origin='lower',cmap='gray_r',vmin=np.percentile(I,40),vmax=np.percentile(I,97)); a.set_title(f"{name} {k*29.2/n:.1f}-{(k+1)*29.2/n:.1f}s",fontsize=8)
plt.tight_layout(); plt.savefig(f'work/g_{name}.png',dpi=60)
