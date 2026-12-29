import wave, numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
fig,ax=plt.subplots(3,1,figsize=(16,12))
for i in (1,2,3):
    w=wave.open(f"work/zip/Transmission_0{i}.wav"); n=w.getnframes()
    x=np.frombuffer(w.readframes(n),dtype='<i2').astype(float)
    ax[i-1].specgram(x,NFFT=512,Fs=24000,noverlap=384,cmap='magma',vmin=-20,vmax=100)
plt.tight_layout(); plt.savefig('work/spec.png',dpi=70)
# interior of off gaps
w=wave.open("work/zip/Transmission_01.wav"); x=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float)
# first long silence: 0..56*120 ; print stats of samples
print(x[:60]); print(x[1000:1040]); 
