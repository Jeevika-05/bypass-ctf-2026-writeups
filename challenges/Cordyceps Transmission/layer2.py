# Layer 2: recover dispatch from F257 evaluation blocks; usage: python3 layer2.py work/out.bin work/dispatch.txt
import sys, json, zlib, random
d = json.load(open(sys.argv[1])); p = 257
def solve(A, b):
    n = len(A); M = [A[i][:] + [b[i]] for i in range(n)]
    for c in range(n):
        piv = next((r for r in range(c, n) if M[r][c] % p), None)
        if piv is None: return None
        M[c], M[piv] = M[piv], M[c]; inv = pow(M[c][c], -1, p); M[c] = [x*inv % p for x in M[c]]
        for r in range(n):
            if r != c and M[r][c]:
                f = M[r][c]; M[r] = [(x - f*y) % p for x, y in zip(M[r], M[c])]
    return [M[i][n] for i in range(n)]
rnd = random.Random(2); out = b''
for blk in d['blocks']:
    rows = [(x, y) for x, y in blk if y is not None]; best = (0, None)
    for _ in range(20000):
        sub = rnd.sample(rows, 8)
        co = solve([[pow(x, k, p) for k in range(8)] for x, _ in sub], [y for _, y in sub])
        if co is None: continue
        cnt = sum(sum(c*pow(x, k, p) for k, c in enumerate(co)) % p == y for x, y in rows)
        if cnt > best[0]: best = (cnt, co)
        if cnt >= len(rows) - 5: break
    print('block agree', best[0], 'of', len(rows)); assert all(0 <= c < 256 for c in best[1])
    out += bytes(best[1])
n = d['configuration']['dispatch_bytes']; out = out[:n]
print(out, 'crc ok', zlib.crc32(out) == d['configuration']['dispatch_crc'])
open(sys.argv[2], 'wb').write(out)
