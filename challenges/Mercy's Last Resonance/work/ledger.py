"""Stage 4: recover the 56 polarity bits by lattice reduction, then open the final envelope. usage: ledger.py OUTDIR"""
import sys, json, hashlib, hmac, time
import numpy as np
out = sys.argv[1]
led = json.load(open(out + "/ledger.txt", encoding="utf-8"))
edges = json.load(open(out + "/edges.json"))
entries = []
for b in range(24):
    entries += sorted(edges[b])[: 3 if b < 8 else 2]
assert len(entries) == 56
compact = lambda o: json.dumps(o, separators=(",", ":")).encode("ascii")
W = [int.from_bytes(hashlib.sha256(compact(e)).digest()[:24], "big") for e in entries]
T = int(led["checksum_decimal"])
n = len(W)

def lll(B, delta=0.99):
    """LLL with exact integer basis (object array) and floating point Gram-Schmidt."""
    m = len(B)
    mu, r = np.zeros((m, m)), np.zeros((m, m))
    r[0, 0] = float(B[0] @ B[0]); k = 1
    while k < m:
        for _ in range(100):
            g = np.array([float(v) for v in B[:k + 1] @ B[k]])
            for j in range(k):
                r[k, j] = g[j] - mu[j, :j] @ r[k, :j]
                mu[k, j] = r[k, j] / r[j, j]
            done = True
            for j in range(k - 1, -1, -1):
                q = int(np.rint(mu[k, j]))
                if abs(mu[k, j]) > 0.51 and q:
                    B[k] = B[k] - q * B[j]
                    mu[k, :j] -= q * mu[j, :j]; mu[k, j] -= q
                    done = False
            if done: break
        s = float(B[k] @ B[k]) - float(mu[k, :k - 1] @ r[k, :k - 1])   # |b*_k + mu b*_{k-1}|^2
        if delta * r[k - 1, k - 1] > s:
            B[[k - 1, k]] = B[[k, k - 1]]
            if k == 1: r[0, 0] = float(B[0] @ B[0])
            k = max(k - 1, 1)
        else:
            r[k, k] = s - mu[k, k - 1] * r[k, k - 1]
            k += 1
    return B

# rows: [2*e_i, 0 | N*w_i] and [-1...-1, 1 | -N*T]; a solution is (+-1,...,+-1, 1, 0)
N = 16
coeff = np.zeros((n + 1, n + 1), dtype=object)
for i in range(n): coeff[i, i] = 1
coeff[n, n] = 1

def basis(shift):
    B = np.zeros((n + 1, n + 2), dtype=object)
    for row in range(n + 1):
        x, t = coeff[row, :n], coeff[row, n]
        B[row, :n] = 2 * x - t
        B[row, n] = t
        B[row, n + 1] = N * (sum(int(a) * (w >> shift) for a, w in zip(x, W)) - int(t) * (T >> shift))
    return B

bits, t0 = None, time.time()
for shift in list(range(176, 0, -16)) + [0]:
    B = lll(basis(shift))
    for row in range(n + 1):
        t = B[row, n]
        x = (B[row, :n] + t) // 2
        coeff[row, :n], coeff[row, n] = x, t
        if abs(t) == 1 and all(abs(v) == 1 for v in B[row, :n]):
            cand = [int(v * t) for v in x]
            if all(c in (0, 1) for c in cand) and sum(c * w for c, w in zip(cand, W)) == T:
                bits = cand
    print(f"shift {shift:3d} done, {time.time()-t0:.0f}s, solved={bits is not None}", flush=True)
    if bits: break
assert bits, "no solution"
print("bits", "".join(map(str, bits)))

material = []
for e, b in zip(entries, bits):
    e = list(e)
    if b: e[3], e[4] = e[4], e[3]
    material.append(e)
env = led["final_envelope"]
ct = bytes.fromhex(env["ciphertext_hex"])
key = hashlib.sha256(compact(material)).digest()
stream = b"".join(hmac.new(key, i.to_bytes(4, "big"), hashlib.sha256).digest() for i in range(len(ct) // 32 + 1))
pt = bytes(a ^ b for a, b in zip(ct, stream))
print("sha256 match:", hashlib.sha256(pt).hexdigest() == env["plaintext_sha256"])
print(pt.decode("utf-8", "replace"))
