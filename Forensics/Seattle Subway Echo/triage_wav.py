import sys, wave, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy import signal
p = sys.argv[1]
w = wave.open(p)
print(w.getparams())
raw = w.readframes(w.getnframes())
dt = {1: np.uint8, 2: np.int16, 4: np.int32}[w.getsampwidth()]
x = np.frombuffer(raw, dt).reshape(-1, w.getnchannels()).astype(float)
sr = w.getframerate()
b = open(p, 'rb').read()
i = 12
while i + 8 <= len(b):
    n = int.from_bytes(b[i+4:i+8], 'little')
    print('chunk', b[i:i+4], n, b[i+8:i+8+min(n, 120)] if b[i:i+4] != b'data' else '')
    i += 8 + n + (n & 1)
print('riff size', int.from_bytes(b[4:8], 'little') + 8, 'file', len(b))
for c in range(x.shape[1]):
    fig, a = plt.subplots(2, 1, figsize=(20, 9), sharex=True)
    t = np.arange(len(x)) / sr
    a[0].plot(t, x[:, c], lw=.4)
    f, tt, S = signal.spectrogram(x[:, c], sr, nperseg=512, noverlap=384)
    a[1].pcolormesh(tt, f, 10*np.log10(S+1e-3), shading='auto')
    plt.tight_layout(); plt.savefig('work/spec%d.png' % c, dpi=90); plt.close()
