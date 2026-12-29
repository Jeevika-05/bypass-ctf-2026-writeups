import numpy as np, sys, re
from tones import ROWS, COLS

x = np.load('x.npy')
D = x[:, 0] - x[:, 1]

PILOT = [(0,0),(0,3),(1,1),(2,0),(1,3),(2,3),(3,1),(0,2),(0,1),(3,0),(1,0),(3,2),(2,1),(3,3),(2,2),(1,2)]
MAP = {k: '0123456789ABCDEF'[i] for i, k in enumerate(PILOT)}

fr = np.concatenate([ROWS, COLS])
n = np.arange(200)
E = np.exp(-2j * np.pi * np.outer(fr, n) / 8000) * np.hanning(200)


def decode(t0, rho, nmax=100000):
    pos = t0
    syms = []
    conf = []
    k = 0
    while k < nmax:
        L = (600 if (k < 16 or (k - 16) % 2 == 0) else 480) * rho
        a = int(pos + L / 2 - 100)
        if a + 200 > len(D) or a < 0:
            break
        v = np.abs(E @ D[a:a + 200])
        r, c = v[:4], v[4:]
        sr, sc = np.sort(r), np.sort(c)
        ri, ci = int(r.argmax()), int(c.argmax())
        syms.append(MAP.get((ri, ci), '?'))
        conf.append(min(sr[-1] / (sr[-2] + 1e-9), sc[-1] / (sc[-2] + 1e-9)))
        pos += L
        k += 1
    return ''.join(syms), conf


if __name__ == '__main__':
    t0 = float(sys.argv[1]) if len(sys.argv) > 1 else 172.0
    rho = float(sys.argv[2]) if len(sys.argv) > 2 else 1.024
    s, conf = decode(t0, rho)
    print(len(s), 'low conf(<1.5)', sum(c < 1.5 for c in conf))
    print(s[:200])
    sy = [m.start() for m in re.finditer('DABCA1', s)]
    print('sync at', sy)
    print('diffs', np.diff(sy))
    open('symbols_grid2.txt', 'w').write(s)
