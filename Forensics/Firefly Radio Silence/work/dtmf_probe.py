import numpy as np
x = np.load('work/x.npy'); L, R = x[:, 0], x[:, 1]; D = L - R
ROWS = np.array([697, 770, 852, 941.]); COLS = np.array([1209, 1336, 1477, 1633.])
def gz(seg, f):
    n = np.arange(len(seg)); e = np.exp(-2j * np.pi * f / 8000 * n)
    return np.abs((seg[:, None] * e[:, None] if False else (seg * e[None, :] .T if False else 0)))  # placeholder
def energy(sig, off, N, s):
    fr = np.concatenate([ROWS, COLS]) * s; tot = 0
    n = np.arange(N); E = np.exp(-2j * np.pi * np.outer(fr, n) / 8000) * np.hanning(N)
    for k in range(40):
        seg = sig[off + k * N: off + (k + 1) * N]
        if len(seg) < N: break
        tot += (np.abs(E @ seg) ** 2).max()
    return tot
best = max(((energy(D, 200, 600, s), s) for s in np.arange(0.960, 0.990, 0.0025)))
print(best)
