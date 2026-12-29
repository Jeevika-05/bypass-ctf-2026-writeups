import numpy as np, sys, json
sys.path.insert(0, 'work'); import tones
x = np.load('work/x.npy'); D = x[:, 0] - x[:, 1]
tr = tones.track(D, win=120, hop=20)
segs = []; prev = None
for p, r, c, ra, ca, *_ in tr:
    k = (r, c); t = p + 60
    if prev is None or k != prev:
        if segs: segs[-1][2] = t
        segs.append([k, t, None]); prev = k
segs[-1][2] = len(D)
PILOT = [(3,1),(2,0),(0,3),(1,0),(0,2),(2,2),(2,3),(1,1),(0,0),(2,1),(3,2),(0,1),(1,3),(3,3),(1,2),(3,0)]
M = {k: '0123456789ABCDEF'[i] for i, k in enumerate(PILOT)}
out = [(M[k], s, e - s) for k, s, e in segs if k in M]
json.dump(out, open('work/segs.json', 'w'))
if __name__ == '__main__':
    n = int(sys.argv[1]); a = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    print(' '.join(f'{c}{round(d/60)}' for c, s, d in out[a:a + n]))
