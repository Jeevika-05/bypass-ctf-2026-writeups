"""Demodulate the sweep pages, repair with Berlekamp-Welch over F_257, inflate. usage: solve.py WAV OUTDIR"""
import sys, os, zlib, numpy as np
P, N, PAGES, SPP = 257, 96, 980, 35
d = open(sys.argv[1], "rb").read()
i = d.find(b"data", 36 + 1029)
x = np.frombuffer(d, dtype="<i2", offset=i + 8).reshape(-1, 2).astype(float)
z = x[:, 0] + 1j * x[:, 1]

n = np.arange(N)
cum = n * (n - 1) / 2            # sum_{k<n} k
T = []
for s in range(257):
    a, b = divmod(s, 17)
    phi = 2 * np.pi * ((700 + 320 * a) * n + 250 * b * cum / 96) / 24000
    T.append(np.exp(1j * phi))
T = np.array(T)

blk = z[:PAGES * SPP * N].reshape(PAGES * SPP, N)
c1 = np.abs(blk @ T.conj().T)            # normal orientation
c2 = np.abs(blk.conj() @ T.conj().T)     # inverted quadrature

def solve_mod(A, y):
    m = [row + [v] for row, v in zip(A, y)]
    rows, cols, r, piv = len(m), len(A[0]), 0, []
    for c in range(cols):
        pr = next((k for k in range(r, rows) if m[k][c] % P), None)
        if pr is None: continue
        m[r], m[pr] = m[pr], m[r]
        inv = pow(m[r][c], -1, P)
        m[r] = [v * inv % P for v in m[r]]
        for k in range(rows):
            if k != r and m[k][c]:
                f = m[k][c]
                m[k] = [(u - f * v) % P for u, v in zip(m[k], m[r])]
        piv.append(c); r += 1
    if any(m[k][cols] for k in range(r, rows)): return None
    sol = [0] * cols
    for k, c in enumerate(piv): sol[c] = m[k][cols]
    return sol

def bw(ys, k=24, e=4):
    for t in range(e, -1, -1):
        A, y = [], []
        for xi, yi in zip(range(1, 33), ys):
            A.append([pow(xi, j, P) for j in range(k + t)] + [-yi * pow(xi, j, P) % P for j in range(t)])
            y.append(yi * pow(xi, t, P) % P)
        s = solve_mod(A, y)
        if s is None: continue
        Q, E = s[:k + t], s[k + t:] + [1]
        out = [0] * k
        for dq in range(k + t - 1, t - 1, -1):
            f = Q[dq]; out[dq - t] = f
            for j in range(t + 1): Q[dq - t + j] = (Q[dq - t + j] - f * E[j]) % P
        if any(Q): continue
        bad = sum(sum(c * pow(xi, j, P) for j, c in enumerate(out)) % P != yi for xi, yi in zip(range(1, 33), ys))
        if bad <= e: return out, bad
    return None

pages, fails, inverted, errs, pilots = {}, [], 0, {}, 0
for p in range(PAGES):
    s = slice(p * SPP, (p + 1) * SPP)
    m1, m2 = c1[s].max(1).sum(), c2[s].max(1).sum()
    c = c2[s] if m2 > m1 else c1[s]
    inverted += m2 > m1
    sym = [int(v) for v in c.argmax(1)]
    pilots += sym[0] == 256
    idx = sym[1] + 257 * sym[2]
    r = bw(sym[3:])
    if r is None or idx >= PAGES: fails.append((p, idx)); continue
    errs[r[1]] = errs.get(r[1], 0) + 1
    pages.setdefault(idx, []).append((p, r[0]))
print("pilots ok", pilots, "inverted", inverted, "repair error counts", errs, "fails", len(fails), fails[:10])
print("distinct page indices", len(pages), "duplicates", {k: len(v) for k, v in pages.items() if len(v) > 1})
missing = [k for k in range(PAGES) if k not in pages]
print("missing", len(missing), missing[:20])
out = []
for k in range(PAGES):
    out += pages[k][0][1] if k in pages else [0] * 24
print("coeffs >255:", sum(v > 255 for v in out))
raw = bytes(v & 255 for v in out)[:23514]
os.makedirs(sys.argv[2], exist_ok=True)
open(os.path.join(sys.argv[2], "stream.bin"), "wb").write(raw)
print("head", raw[:16].hex())
o = zlib.decompressobj()
plain = o.decompress(raw)
open(os.path.join(sys.argv[2], "plain.bin"), "wb").write(plain)
print("inflated", len(plain), "eof", o.eof, plain[:600])
