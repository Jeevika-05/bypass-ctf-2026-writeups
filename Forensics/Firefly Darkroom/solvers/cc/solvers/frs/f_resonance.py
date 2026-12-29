import json, sys, itertools, random, zlib
from fractions import Fraction as F
obs = {e['name']: e['json'] for e in json.load(open(sys.argv[1]))['observations']}
cal, ring = obs['impulse-calibration.json'], obs['shuffled-ring.json']
tr = cal['trials']; print(len(tr), 'trials', cal['faults'], 'faults')
lo, hi = cal['coefficient_range']; blo, bhi = cal['bias_range']
def solve(rows, rhs):
    n = len(rows[0]); M = [[F(v) for v in r] + [F(b)] for r, b in zip(rows, rhs)]
    for c in range(n):
        p = next((r for r in range(c, n) if M[r][c] != 0), None)
        if p is None: return None
        M[c], M[p] = M[p], M[c]; iv = 1 / M[c][c]; M[c] = [v * iv for v in M[c]]
        for r in range(n):
            if r != c and M[r][c] != 0:
                f = M[r][c]; M[r] = [a - f * b for a, b in zip(M[r], M[c])]
    return [M[i][n] for i in range(n)]
best = None; random.seed(5)
for it in range(40000):
    sub = random.sample(tr, 9)
    sol = solve([w[1:] + [1] for w, _ in sub], [r - w[0] for w, r in sub])
    if sol is None or any(v.denominator != 1 for v in sol): continue
    co = [int(v) for v in sol[:8]]; b = int(sol[8])
    if any(not lo <= c <= hi for c in co) or not blo <= b <= bhi: continue
    inl = sum(1 for w, r in tr if w[0] + sum(c * x for c, x in zip(co, w[1:])) + b == r)
    if best is None or inl > best[0]: best = (inl, co, b)
    if inl >= len(tr) - cal['faults']: break
print(best); inl, co, b = best
coef = [1] + co
ys = ring['samples']; hist = ring['history_oldest_first']; n = len(ys)
res = []
for rot in range(n):
    seq = ys[rot:] + ys[:rot]; xs = list(hist); ok = True  # xs oldest-first, appended
    for y in seq:
        x = y - b - sum(coef[i] * xs[-i] for i in range(1, 9))
        if not 0 <= x < 128: ok = False; break
        xs.append(x)
    if ok:
        msg = bytes(xs[8:])
        if zlib.crc32(msg) == ring['message_crc32']: res.append((rot, msg))
print(res)
rot, msg = res[0]
ans = msg.decode() + '|' + ','.join(map(str, coef + [b])); print(ans); open(sys.argv[2], 'w').write(ans)
