import wave, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
w = wave.open('Dead_Air_Hymn.wav')
x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1,2).astype(float)
F=[697,770,852,941,1209,1336,1477,1633]
W=200; h=10; N=24000
win=np.hanning(W); n=np.arange(W)
basis=np.exp(-2j*np.pi*np.outer(F,n)/8000)*win
fig,ax=plt.subplots(6,1,figsize=(24,18))
for ch in (0,1):
    S=np.array([np.abs(basis@x[s:s+W,ch]) for s in range(0,N,h)]).T
    for k in range(3):
        a=k*8000//h; b=(k+1)*8000//h
        ax[ch*3+k].imshow(S[:,a:b],aspect='auto',extent=[a*h,b*h,7.5,-.5])
        ax[ch*3+k].set_xticks(range(a*h,b*h+1,480)); ax[ch*3+k].set_title(f'ch{ch}')
plt.tight_layout(); plt.savefig('tones.png',dpi=70)
