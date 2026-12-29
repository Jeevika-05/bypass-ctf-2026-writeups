# Black Pendulum: Phantom Clock (from Saint Mary's Circuit r12 part 2)
import json, sys, collections
import numpy as np
s2 = json.load(open(sys.argv[1]))['observations'][0]['json']
imp = s2['impulses']; N = len(imp)
x0r = np.arange(s2['initial_x_bounds'][0], s2['initial_x_bounds'][1] + 1); v0r = np.arange(s2['initial_v_bounds'][0], s2['initial_v_bounds'][1] + 1); dr = np.arange(s2['divisors'][0], s2['divisors'][1] + 1)
X0, V0, D = np.meshgrid(x0r, v0r, dr, indexing='ij'); X0 = X0.ravel().astype(np.int64); V0 = V0.ravel().astype(np.int64); D = D.ravel().astype(np.int64)
x = X0.copy(); v = V0.copy()
for t in range(N):
    v = v + imp[t] - np.floor_divide(x, D); x = x + v
final = s2['final_position']
idx = np.where((x == final) & (v >= s2['final_velocity_bounds'][0]) & (v <= s2['final_velocity_bounds'][1]))[0]; print('cands', len(idx))
R = s2['readings']; res = []
for i in idx:
    xx, vv, dv = int(X0[i]), int(V0[i]), int(D[i]); xs = []; x_ = xx; v_ = vv
    for t in range(N): v_ = v_ + imp[t] - (x_ // dv); x_ = x_ + v_; xs.append(x_)
    fv = v_
    for k in range(s2['clock_shifts'][0], s2['clock_shifts'][1] + 1):
        for g in s2['gain_options']:
            c = collections.Counter()
            for r in R:
                tt = r['tick'] + k
                if 0 <= tt < N: c[r['sensor'] - g * xs[tt]] += 1
            if not c: continue
            b, cnt = c.most_common(1)[0]
            if cnt >= len(R) - s2['corrupt_count'] and s2['bias_bounds'][0] <= b <= s2['bias_bounds'][1]:
                bad = sorted(r['tick'] for r in R if not (0 <= r['tick'] + k < N) or r['sensor'] - g * xs[r['tick'] + k] != b)
                res.append((xx, vv, dv, fv, k, g, b, bad))
print(res)
assert len(res) >= 1
xx, vv, dv, fv, k, g, b, bad = res[0]
a2 = '%d,%d,%d,%d,%d,%d,%d|%s' % (xx, vv, dv, fv, k, g, b, ','.join(map(str, bad))); print(a2)
open(sys.argv[2], 'w').write(a2)
