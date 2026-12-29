# Render orientations of the 2-8.6 kHz spectrogram band of fragment N (arg) at higher resolution
import wave, numpy as np, sys
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.signal import stft
N=int(sys.argv[1])
w=wave.open(f"work/zip/Transmission_0{N}.wav")
x=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float)
f,t,Z=stft(x,fs=24000,nperseg=1024,noverlap=960)
m=(f>=2000)&(f<=8600); S=20*np.log10(np.abs(Z[m])+1)
fig,ax=plt.subplots(4,1,figsize=(18,16))
for a,(nm,im) in zip(ax,(("norm",S),("flipv",S[::-1]),("fliph",S[:,::-1]),("rot180",S[::-1,::-1]))):
    a.imshow(im,aspect='auto',origin='lower',cmap='gray_r',vmin=20,vmax=70); a.set_title(nm)
plt.tight_layout(); plt.savefig(f'work/orient{N}.png',dpi=60)
