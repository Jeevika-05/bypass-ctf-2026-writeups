# Spectrogram of fragment N with various frequency-axis warps (linear, mel, log, sqrt, inverse mel) to undistort text
import wave, numpy as np, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import stft
from scipy.interpolate import interp1d
N=int(sys.argv[1])
w=wave.open(f"work/zip/Transmission_0{N}.wav")
x=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float)
f,t,Z=stft(x,fs=24000,nperseg=1024,noverlap=960)
S=20*np.log10(np.abs(Z)+1)
lo,hi=2000,8600
warps={
 'mel':lambda f:2595*np.log10(1+f/700),
 'log':lambda f:np.log(f),
 'sqrt':lambda f:np.sqrt(f),
 'sq':lambda f:f**2,
}
fig,ax=plt.subplots(len(warps),1,figsize=(18,4*len(warps)))
for a,(nm,g) in zip(ax,warps.items()):
    u=np.linspace(g(lo),g(hi),300)
    # target freq for each uniform u: invert numerically
    ff=np.linspace(lo,hi,20000); fi=np.interp(u,g(ff),ff)
    im=np.array([np.interp(fi,f,S[:,j]) for j in range(S.shape[1])]).T
    a.imshow(im,aspect='auto',origin='lower',cmap='gray_r',vmin=20,vmax=70); a.set_title(nm)
plt.tight_layout(); plt.savefig(f'work/warp{N}.png',dpi=55)
