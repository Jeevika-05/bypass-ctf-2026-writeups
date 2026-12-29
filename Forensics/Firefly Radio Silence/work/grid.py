import numpy as np, sys, re
sys.path.insert(0, 'work'); import tones
x = np.load('work/x.npy'); D = x[:, 0] - x[:, 1]
PILOT = tones.__dict__.get('PILOT') or [(3,1),(2,0),(0,3),(1,0),(0,2),(2,2),(2,3),(1,1),(0,0),(2,1),(3,2),(0,1),(1,3),(3,3),(1,2),(3,0)]
MAP = {k: '0123456789ABCDEF'[i] for i, k in enumerate(PILOT)}
fr = np.concatenate([tones.ROWS, tones.COLS])
def classify(seg):
    n = np.arange(len(seg)); E = np.exp(-2j * np.pi * np.outer(fr, n) / 8000) * np.hanning(len(seg))
    a = np.abs(E @ seg); r, c = a[:4], a[4:]
    return (int(r.argmax()), int(c.argmax())), min(np.sort(r)[-1] / (np.sort(r)[-2] + 1e-9), np.sort(c)[-1] / (np.sort(c)[-2] + 1e-9))
pos = 200; syms = []; dur = [600] * 16
k = 0; conf = []
while pos + 480 <= len(D):
    L = 600 if (k < 16 or (k - 16) % 2 == 0) else 480
    mid = pos + L // 2; seg = D[mid - 120: mid + 120]
    key, cf = classify(seg); syms.append(MAP[key]); conf.append(cf); pos += L; k += 1
s = ''.join(syms)
if __name__ == '__main__':
    print(len(s), 'minconf', min(conf), 'low conf idx', [i for i, c in enumerate(conf) if c < 1.5][:30])
    print(s[:120]); print([m.start() for m in re.finditer('DABCA1', s)])
    open('work/symbols_grid.txt', 'w').write(s)
