"""Stage 2a: align the 240 passes, read calibration, invert the 3-tap mix. usage: unmix.py WAV SPEC OUTDIR"""
import sys, json, itertools, numpy as np
d = open(sys.argv[1], "rb").read()
i = d.find(b"data", 36 + 1029)
x = np.frombuffer(d, dtype="<i2", offset=i + 8).reshape(-1, 2).astype(np.int64)[3292800:]
spec = json.load(open(sys.argv[2], encoding="utf-8"))
a = spec["acquisition"]
L, sync = a["fixed_pass_frames"], np.array(a["sync_iq"])
assert len(x) == 240 * L
wirings = list(itertools.product((0, 1), (1, -1), (1, -1)))
def wire(seg, w):
    swap, p, q = w
    s = seg[:, ::-1] if swap else seg
    return s * np.array([p, q])

banks, lags = {}, []
for k in range(240):
    seg = x[k * L:(k + 1) * L]
    hits = [(lag, w) for lag in range(32) for w in wirings if np.array_equal(wire(seg[lag:lag + 11], w), sync)]
    assert len(hits) == 1, (k, hits)
    lag, w = hits[0]; lags.append(lag)
    c = wire(seg, w)[lag:]
    # erasure marks show up as +/-32767 pairs, before or after the wiring correction
    er = (np.abs(c) >= 32767).all(axis=1)
    a1, a2 = c[11], c[12]
    b, r = (a1[0] - 1000) // 73, (-700 - a1[1]) // 41
    assert tuple(a1) == (1000 + 73*b, -700 - 41*r) and tuple(a2) == (-1200 - 13*r, 400 + 31*b), (k, a1, a2)
    cal = c[13:133].reshape(8, 3, 5, 2)
    calz = cal[..., 0] + 1j * cal[..., 1]
    y = c[133:133 + 8192]
    banks.setdefault(int(b), {})[int(r)] = (calz, er[13:133].reshape(8, 3, 5), y[:, 0] + 1j * y[:, 1], er[133:133 + 8192])
print("banks", len(banks), "receivers per bank", sorted({tuple(sorted(v)) for v in banks.values()}))

S_all = np.zeros((24, 8, 8192), complex)
for b in range(24):
    M = np.zeros((3, 10, 8), complex)
    votes_bad = 0
    for r in range(10):
        calz, cer, _, _ = banks[b][r]
        for s in range(8):
            reps = [tuple(calz[s, j]) for j in range(3)]
            best = max(reps, key=reps.count)
            assert reps.count(best) >= 2, (b, r, s, reps)
            votes_bad += 3 - reps.count(best)
            assert all(v == 0 for v in best[3:]), (b, r, s, best)
            M[:, r, s] = np.array(best[:3]) / 2500
    frac = np.abs(M - np.round(M)).max()
    Y = np.array([banks[b][r][2] for r in range(10)])
    E = np.array([banks[b][r][3] for r in range(10)])
    S = np.zeros((8192, 8), complex)
    cache, worst, minlive = {}, 0.0, 10
    for n in range(8192):
        live = tuple(np.flatnonzero(~E[:, n]))
        minlive = min(minlive, len(live))
        if live not in cache:
            A = M[0, list(live)]
            cache[live] = (np.linalg.pinv(A), A, np.linalg.cond(A))
        pinv, A, _ = cache[live]
        rhs = Y[list(live), n].copy()
        for t in (1, 2):
            if n >= t: rhs -= M[t, list(live)] @ S[n - t]
        sol = pinv @ rhs
        S[n] = np.round(sol.real) + 1j * np.round(sol.imag)
        res = np.abs(A @ S[n] - rhs).max()
        worst = max(worst, res)
        if res > 1e-6:
            print(" bank", b, "first mismatch at n", n, "residual", res, "live", len(live), "cond", cache[live][2]); break
    S_all[b] = S.T
    cond = max(v[2] for v in cache.values())
    print(f"bank {b:2d} calib outliers {votes_bad} M noninteger {frac:.3g} min live {minlive} max cond {cond:.1f} worst residual {worst:.3g} |S|max {np.abs(S).max():.0f}")
np.save(sys.argv[3] + "/sources.npy", S_all)
