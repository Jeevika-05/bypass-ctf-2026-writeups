# Segment glyphs of the upper/lower spectrogram text lines, cluster identical shapes, print symbol sequences
import wave, numpy as np
from scipy.signal import stft
from scipy.ndimage import gaussian_filter, label, binary_opening, binary_closing
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
xs=[]
for i in (1,2,3):
    w=wave.open(f"work/zip/Transmission_0{i}.wav"); xs.append(np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float))
x=np.concatenate(xs)
f,t,Z=stft(x,fs=24000,nperseg=1024,noverlap=896)
P=np.abs(Z); hop=128/24000
res={}
for name,(lo,hi) in {'upper':(5400,8100),'lower':(2200,5050)}.items():
    m=(f>=lo)&(f<=hi); I=gaussian_filter(np.log(P[m]+1),(1.2,3.0))
    B=I>np.percentile(I,65)
    B=binary_opening(B,np.ones((3,3)))
    col=B.sum(0)>2
    # segment by gaps >= 12 columns
    segs=[];s=None;gap=0
    for j,v in enumerate(col):
        if v:
            if s is None: s=j
            gap=0; e=j
        else:
            if s is not None:
                gap+=1
                if gap>=10: segs.append((s,e)); s=None
    if s is not None: segs.append((s,e))
    segs=[(a,b) for a,b in segs if b-a>40]
    print(name,len(segs),[(round(a*hop,2),round(b*hop,2)) for a,b in segs])
    res[name]=(B,segs)
# contact sheet
rows=[]
fig,ax=plt.subplots(2,20,figsize=(40,6))
for r,name in enumerate(('upper','lower')):
    B,segs=res[name]
    for k in range(20):
        ax[r,k].axis('off')
        if k<len(segs):
            a,b=segs[k]; ax[r,k].imshow(B[:,a:b+1],aspect='auto',origin='lower',cmap='gray_r'); ax[r,k].set_title(f"{name[0]}{k} {a*hop:.1f}",fontsize=9); ax[r,k].axis('on')
plt.tight_layout(); plt.savefig('work/sheet.png',dpi=40)
