# Eroded (thinner strokes) crops, plus compressed in time by 2 so letters look closer to natural proportions
import wave, numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import stft
from scipy.ndimage import gaussian_filter, binary_erosion, binary_opening
xs=[]
for i in (1,2,3):
    w=wave.open(f"work/zip/Transmission_0{i}.wav"); xs.append(np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float))
x=np.concatenate(xs)
f,t,Z=stft(x,fs=24000,nperseg=512,noverlap=448)
P=np.abs(Z)
out={}
for name,(lo,hi) in {'upper':(5400,8100),'lower':(2200,5050)}.items():
    m=(f>=lo)&(f<=hi); I=np.log(gaussian_filter(P[m],(0.8,2.0))+1)
    B=I>np.percentile(I,65)
    B=binary_opening(B,np.ones((3,3)))
    # thin
    Bt=binary_erosion(B,np.ones((5,9)))
    out[name]=(B,Bt)
fig,ax=plt.subplots(4,1,figsize=(18,10))
for r,(name,k) in enumerate([('upper',1),('lower',1)]):
    B,Bt=out[name]; W=B.shape[1]; h=W//2
    for c in range(2):
        ax[r*2+c].imshow(Bt[:,c*h:(c+1)*h],aspect=0.12*B.shape[0]/B.shape[0]*3.2,origin='lower',cmap='gray_r')
plt.tight_layout(); plt.savefig('work/thin.png',dpi=55)
print(out['upper'][0].shape)
