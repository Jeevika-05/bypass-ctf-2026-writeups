import wave, numpy as np
from scipy.signal import stft
from scipy.ndimage import gaussian_filter, zoom
xs=[]
for i in (1,2,3):
    w=wave.open(f"work/zip/Transmission_0{i}.wav"); xs.append(np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float))
x=np.concatenate(xs)
f,t,Z=stft(x,fs=24000,nperseg=1024,noverlap=896)
P=np.abs(Z); hop=128/24000
L={}
for name,(lo,hi) in {'upper':(5400,8100),'lower':(2200,5050)}.items():
    m=(f>=lo)&(f<=hi); I=gaussian_filter(np.log(P[m]+1),(1.2,3.0)); B=(I>np.percentile(I,65)).astype(float)
    L[name]=zoom(B,(64/B.shape[0],1),order=1)
u,l=L['upper'],L['lower']
n=u.shape[1]
best=[]
for flipy in (0,1):
  for flipx in (0,1):
    ll=l[::-1] if flipy else l
    ll=ll[:,::-1] if flipx else ll
    for lag in range(-3000,3000,4):
        a=u[:,max(0,lag):n+min(0,lag)]; b=ll[:,max(0,-lag):n-max(0,lag)]
        k=min(a.shape[1],b.shape[1])
        if k<3000: continue
        a=a[:,:k]-a[:,:k].mean(); b=b[:,:k]-b[:,:k].mean()
        c=(a*b).sum()/np.sqrt((a*a).sum()*(b*b).sum())
        best.append((c,flipy,flipx,lag*hop))
best.sort(reverse=True); print(best[:8])
