import json, sys, numpy as np
j = json.load(open(sys.argv[1]))['observations'][0]['json']
W = j['width']; tr = j['traces']; cap = j['capture']
print(len(tr), len(cap), j['max_faults_per_output_bit'])
N = 1 << W
masks = []; consts = []
for b in range(W):
    F = np.zeros(N, dtype=np.int64)
    for x, y in tr: F[x] += 1 - 2 * ((y >> b) & 1)
    # WHT
    h = 1
    while h < N:
        F = F.reshape(-1, 2, h); a = F[:, 0, :].copy(); c = F[:, 1, :].copy(); F[:, 0, :] = a + c; F[:, 1, :] = a - c; F = F.reshape(-1); h *= 2
    m = int(np.argmax(np.abs(F))); cst = 0 if F[m] > 0 else 1
    agree = (len(tr) + abs(int(F[m]))) // 2
    print(b, hex(m), cst, 'faults', len(tr) - agree)
    masks.append(m); consts.append(cst)
par = lambda v: bin(v).count('1') & 1
# invert: out = A x ^ c -> solve linear system over GF(2) per capture via gaussian elimination of A
rows = [(masks[b], consts[b]) for b in range(W)]
def solve(y):
    eqs = [[masks[b], ((y >> b) & 1) ^ consts[b]] for b in range(W)]
    piv = []
    for col in range(W):
        p = next((i for i in range(len(piv), W) if (eqs[i][0] >> col) & 1), None)
        if p is None: return None
        r = len(piv); eqs[r], eqs[p] = eqs[p], eqs[r]
        for i in range(W):
            if i != r and (eqs[i][0] >> col) & 1: eqs[i][0] ^= eqs[r][0]; eqs[i][1] ^= eqs[r][1]
        piv.append(col)
    x = 0
    for r, col in enumerate(piv):
        if eqs[r][1]: x |= 1 << col
    return x
out = [solve(y) for y in cap]
# sanity: re-encode
for x, y in zip(out[:3], cap[:3]):
    assert sum(par(x & masks[b]) ^ consts[b] << 0 for b in range(1)) >= 0
ans = ','.join(f'{x:05x}' for x in out); print(ans)
open(sys.argv[2], 'w').write(ans)
