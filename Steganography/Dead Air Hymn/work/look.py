import wave, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
w = wave.open('Dead_Air_Hymn.wav')
x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1,2).astype(float)
fig, ax = plt.subplots(4,1, figsize=(24,14))
for c in range(2):
    ax[2*c].plot(np.arange(len(x))[::4]/8000, x[::4,c], lw=.3); ax[2*c].set_title(f'ch{c}')
    ax[2*c+1].specgram(x[:,c]+1e-9, NFFT=512, Fs=8000, noverlap=256)
plt.tight_layout(); plt.savefig('spec.png', dpi=70)
print([ (x[:,c].std(), np.abs(x[:,c]).max()) for c in range(2)], np.corrcoef(x[:,0],x[:,1])[0,1])
