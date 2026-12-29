"""Stage 2b: fit the sweeps, find the registered pairs, solve the route, decrypt. usage: finish.py SPEC OUTDIR"""
import sys, json, itertools, hashlib, hmac, numpy as np
from fractions import Fraction
spec = json.load(open(sys.argv[1], encoding="utf-8"))
S = np.load(sys.argv[2] + "/sources.npy")
N, FS = 8192, 24000
reg, route = spec["intersection_register"], spec["route"]
lat = spec["sweep_registry"]["coefficient_lattice"]
x = np.arange(N) / N

def fit(b):
    mode = next(m for m in spec["sweep_registry"]["modes"] if m["bank_range"][0] <= b <= m["bank_range"][1])
    deg = mode["degree"]
    data = []
    for s in range(8):
        z = S[b, s]
        d = z[1:] * z[:-1].conj()
        ok = np.flatnonzero(d != 0)
        data.append((ok, np.angle(d[ok]) * FS / (2 * np.pi), np.sqrt(np.abs(d[ok]))))
    best = None
    for clock, rho in itertools.product(range(-3, 4), mode["rho_quarters"]):
        u = x + clock * x * (1 - x) / 16
        cost, coeffs = 0.0, []
        for ok, f, w in data:
            uu = u[ok]; den = 1 + rho * uu / 4
            V = np.vander(uu, deg + 1, increasing=True) / den[:, None]
            fixed = {}
            for k in range(deg, -1, -1):          # highest first: solve, snap to its lattice, refit the rest
                free = [j for j in range(deg + 1) if j not in fixed]
                t = f - sum(V[:, j] * v for j, v in fixed.items())
                sol = np.linalg.lstsq(V[:, free] * w[:, None], t * w, rcond=None)[0]
                fixed[k] = int(round(sol[free.index(k)] / lat[k])) * lat[k]
            c = [fixed[j] for j in range(deg + 1)]
            cost += np.sum((w * (f - V @ c)) ** 2) / np.sum(w ** 2)
            coeffs.append(c)
        if best is None or cost < best[0]: best = (cost, clock, rho, coeffs)
    return mode["mode"], best

def polymul(a, b):
    o = [0] * (len(a) + len(b) - 1)
    for i, u in enumerate(a):
        for j, v in enumerate(b): o[i + j] += u * v
    return o

def integral(p, a, b):
    return sum(Fraction(c, k + 1) * (b ** (k + 1) - a ** (k + 1)) for k, c in enumerate(p))

def register(mode):
    r = reg["Q" if mode == "Q" else "C_and_R"]
    ranges = [range(lo, hi + 1) for lo, hi in r["roots"]]
    for roots in itertools.product(*ranges):
        for g in range(r["g"][0], r["g"][1] + 1):
            D = [g]
            for root in roots: D = polymul(D, [-root, 1])      # in x = 16u
            tag = g - 3 if mode == "Q" else roots[1] - 5
            area = 12 * sum(abs(integral(D, a, b)) for a, b in zip(roots, roots[1:]))
            assert area.denominator == 1
            diff = tuple(c * 16 ** k for k, c in enumerate(D))  # in u
            yield diff, (roots[0] - 1, roots[-1] - 12, tag, g, int(area))

edges, allc = [], []
for b in range(24):
    mode, (cost, clock, rho, coeffs) = fit(b)
    table = dict(register(mode))
    found = []
    for p, q in itertools.combinations(coeffs, 2):
        diff = tuple(i - j for i, j in zip(p, q))
        hit = table.get(diff) or table.get(tuple(-v for v in diff))
        if hit:
            lo, hi = sorted([p, q])
            src, dst, tag, g, area = hit
            found.append([b, mode, rho, lo, hi, src, dst, tag, g, area])
    print(f"bank {b:2d} {mode} clock {clock:+d} rho {rho} rms {np.sqrt(cost/8):.2f} Hz pairs {len(found)} edges {[(e[5], e[6]) for e in found]}")
    edges.append(found)
    allc.append({"mode": mode, "rho": rho, "coeffs": coeffs})
json.dump(edges, open(sys.argv[2] + "/edges.json", "w"))
json.dump(allc, open(sys.argv[2] + "/coeffs.json", "w"))

# meet in the middle over the two halves of the route
c1, c2 = route["checks"]
m1, m2 = c1["modulus"], c2["modulus"]
def weight(e):
    b, _, _, _, _, src, dst, tag, g, area = e
    return area, (b + 1) * (area + 19 * tag + 7 * g + 11 * src + 13 * dst)

def walk(banks, start):
    front = [(start, 0, 0, ())]
    for b in banks:
        front = [(e[6], (s1 + weight(e)[0]) % m1, (s2 + weight(e)[1]) % m2, path + (e,))
                 for node, s1, s2, path in front for e in edges[b] if e[5] == node]
    return front

left = {}
for node, s1, s2, path in walk(range(12), route["start"]):
    left.setdefault((node, s1, s2), []).append(path)
sols = []
for mid in range(4):
    for node, s1, s2, path in walk(range(12, 24), mid):
        if node != route["finish"]: continue
        for head in left.get((mid, (c1["value"] - s1) % m1, (c2["value"] - s2) % m2), []):
            sols.append(list(head + path))
print("routes satisfying both checks:", len(sols))

audit = spec["sealed_audit"]
ct = bytes.fromhex(audit["ciphertext_hex"])
for material in sols:
    key = hashlib.sha256(json.dumps(material, separators=(",", ":")).encode("ascii")).digest()
    stream = b"".join(hmac.new(key, i.to_bytes(4, "big"), hashlib.sha256).digest() for i in range(len(ct) // 32 + 1))
    pt = bytes(a ^ b for a, b in zip(ct, stream))
    ok = hashlib.sha256(pt).hexdigest() == audit["plaintext_sha256"]
    print("sha256 match:", ok)
    if ok:
        open(sys.argv[2] + "/audit.txt", "wb").write(pt)
        print(pt.decode("utf-8", "replace"))
