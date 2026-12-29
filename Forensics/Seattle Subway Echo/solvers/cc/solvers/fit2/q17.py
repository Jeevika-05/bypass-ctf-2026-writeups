"""Batch 17: parity-coupled bit permutation (per-bit affine RANSAC) and subset transcript (meet in the middle)."""
import hashlib, random


def solve_gf2(rows, rhs, n):
    piv = {}
    for r, v in zip(rows, rhs):
        r |= v << n
        for c in sorted(piv, reverse=True):
            if r >> c & 1:
                r ^= piv[c]
        low = r & ((1 << n) - 1)
        if low == 0:
            if r >> n & 1:
                return None
            continue
        c = low.bit_length() - 1
        for k in list(piv):
            if piv[k] >> c & 1:
                piv[k] ^= r
        piv[c] = r
    if len(piv) < n:
        return None
    return sum(1 << c for c, r in piv.items() if r >> n & 1)


par = lambda v: bin(v).count("1") & 1


def parity_perm(case):
    j = case["observations"][0]["json"]
    pr = j["probes"]
    rng = random.Random(17)
    mask, const, faults = [], [], 0
    for i in range(32):
        rows = [1 | (x << 1) for x, _ in pr]
        ys = [y >> i & 1 for _, y in pr]
        best = None
        for _ in range(600):
            idx = rng.sample(range(len(pr)), 33)
            s = solve_gf2([rows[t] for t in idx], [ys[t] for t in idx], 33)
            if s is None:
                continue
            bad = sum(par(rows[t] & s) != ys[t] for t in range(len(pr)))
            if best is None or bad < best[0]:
                best = (bad, s)
        faults += best[0]
        mask.append(best[1] >> 1); const.append(best[1] & 1)
    print("  total false output bits:", faults)
    cands = []
    for t in range(32):
        m = mask[0] ^ (1 << t)
        pi = []
        for i in range(32):
            d = mask[i] ^ m
            if d == 0 or d & (d - 1):
                break
            pi.append(d.bit_length() - 1)
        else:
            if sorted(pi) == list(range(32)):
                cands.append((m, pi))
    assert len(cands) == 1, len(cands)
    m, pi = cands[0]
    words = []
    for y in j["target"]:
        sols = []
        for P in (0, 1):
            x = 0
            for i in range(32):
                x |= ((y >> i & 1) ^ const[i] ^ P) << pi[i]
            if par(m & x) == P:
                sols.append(x)
        assert len(sols) == 1, len(sols)
        words.append(sols[0])
    msg = b"".join(w.to_bytes(4, "little") for w in words).rstrip(b"\0").decode("ascii")
    assert hashlib.sha256(msg.encode()).hexdigest() == j["answer_sha256"], msg
    return msg


def subset(case):
    j = case["observations"][0]["json"]
    w = j["weights"]
    n, k = len(w), 15
    h = n // 2

    def enum(lo, hi):
        out = {}
        for mask in range(1 << (hi - lo)):
            s = c = cnt = 0
            for b in range(hi - lo):
                if mask >> b & 1:
                    s += w[lo + b]; c += (lo + b + 1) ** 3; cnt += 1
            out.setdefault((cnt, s, c), []).append(mask)
        return out
    L, R = enum(0, h), enum(h, n)
    sols = []
    for (cnt, s, c), ms in L.items():
        for ms2 in R.get((k - cnt, j["sum"] - s, j["check"] - c), []):
            for a in ms:
                sols.append(sorted([b for b in range(h) if a >> b & 1] + [h + b for b in range(n - h) if ms2 >> b & 1]))
    assert len(sols) == 1, len(sols)
    ans = ",".join(map(str, sols[0]))
    assert hashlib.sha256(ans.encode()).hexdigest() == j["answer_sha256"], "sha mismatch"
    return ans


SOLVERS = [parity_perm, subset]
