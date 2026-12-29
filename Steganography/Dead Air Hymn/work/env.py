import wave, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
w = wave.open('Dead_Air_Hymn.wav')
x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1,2).astype(float)
fig,ax=plt.subplots(4,1,figsize=(24,12))
for k in range(2):
    for c in range(2):
        a=k*3000; ax[k*2+c].plot(range(a,a+3000),x[a:a+3000,c],lw=.5); ax[k*2+c].set_xticks(range(a,a+3001,120)); ax[k*2+c].grid()
plt.tight_layout(); plt.savefig('env.png',dpi=70)
