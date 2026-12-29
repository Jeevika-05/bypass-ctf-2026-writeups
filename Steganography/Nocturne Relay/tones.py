import numpy as np, sys
x = np.load('x.npy')
L, R = x[:, 0], x[:, 1]
S = 0.975
ROWS = np.array([697, 770, 852, 941.]) * S
COLS = np.array([1209, 1336, 1477, 1633.]) * S


def track(sig, win=240, hop=60):
    n = np.arange(win)
    fr = np.concatenate([ROWS, COLS])
    E = np.exp(-2j * np.pi * np.outer(fr, n) / 8000) * np.hanning(win)
    out = []
    for p in range(0, len(sig) - win, hop):
        a = np.abs(E @ sig[p:p + win])
        r = a[:4]; c = a[4:]
        out.append((p, int(r.argmax()), int(c.argmax()), r.max(), c.max(), np.sort(r)[-2], np.sort(c)[-2]))
    return out


def rle(tr):
    runs = []
    for p, r, c, ra, ca, r2, c2 in tr:
        key = (r, c)
        if runs and runs[-1][0] == key:
            runs[-1][2] = p
        else:
            runs.append([key, p, p])
    return runs


if __name__ == '__main__':
    sig = {'D': L - R, 'L': L, 'R': R, 'S': L + R}[sys.argv[1]]
    tr = track(sig)
    for k, s, e in rle(tr)[:int(sys.argv[2])]:
        print(k, s, e, e - s + 60)
