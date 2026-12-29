"""Batch 14: Mealy-machine input recovery and an affine GF(2) encoder with corrupted calibration bits (RANSAC per output bit)."""
import hashlib, random


def statebus(case):
    j = case["observations"][0]["json"]
    out, nxt = {}, {}
    for s, i, o, n in j["probes"]:
        out[(s, o)] = i       # (state, output) -> input (bijection per state)
        nxt[(s, i)] = n
    st, ins = 0, []
    for o in j["target"]:
        i = out[(st, o)]
        ins.append(i)
        st = nxt[(st, i)]
    ans = "".join(map(str, ins))
    assert hashlib.sha256(ans.encode()).hexdigest() == j["answer_sha256"], "sha mismatch"
    return ans


def gf2_solve_exact(rows, rhs, n):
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
    sol = 0
    for c, r in piv.items():
        if r >> n & 1:
            sol |= 1 << c
    return sol


def lattice(case):
    j = case["observations"][0]["json"]
    W, tr = j["width"], j["traces"]
    rng = random.Random(14)
    masks, consts = [], []
    for b in range(W):
        rows = [1 | (x << 1) for x, _ in tr]      # bit0 = constant, bits1.. = input bits
        ys = [y >> b & 1 for _, y in tr]
        for _ in range(100000):
            idx = rng.sample(range(len(tr)), W + 1)
            sol = gf2_solve_exact([rows[i] for i in idx], [ys[i] for i in idx], W + 1)
            if sol is None:
                continue
            bad = sum((bin(rows[i] & sol).count("1") & 1) != ys[i] for i in range(len(tr)))
            if bad <= j["max_faults_per_output_bit"]:
                masks.append(sol >> 1); consts.append(sol & 1)
                break
        else:
            raise ValueError("bit %d" % b)
    # invert: out_b = parity(mask_b & x) ^ const_b
    def enc(x):
        return sum(((bin(masks[b] & x).count("1") & 1) ^ consts[b]) << b for b in range(W))
    # build inverse by solving the linear system per capture value
    res = []
    for y in j["capture"]:
        rows = [masks[b] | 1 << W for b in range(W)]
        sol = gf2_solve_exact([m & ((1 << W) - 1) for m in masks], [(y >> b & 1) ^ consts[b] for b in range(W)], W)
        assert sol is not None and enc(sol) == y
        res.append("%05x" % sol)
    return ",".join(res)


SOLVERS = [statebus, lattice]
