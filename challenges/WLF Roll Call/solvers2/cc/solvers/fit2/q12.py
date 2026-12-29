"""Batch 12: triangular quadratic GF(2) map (recover per-bit structure, invert) and min-cost 4-colouring (CP-SAT, lexicographic)."""
import hashlib, itertools
from ortools.sat.python import cp_model


def gf2_solve(rows, rhs, n):
    """rows: list of int bitmasks over n unknowns; returns (solution or None, rank)."""
    piv = {}
    for r, v in zip(rows, rhs):
        r |= v << n
        for c, (pr) in list(piv.items()):
            pass
        for c in sorted(piv):
            if r >> c & 1:
                r ^= piv[c]
        low = r & ((1 << n) - 1)
        if low == 0:
            if r >> n & 1:
                return None, len(piv)
            continue
        c = low.bit_length() - 1
        for k in list(piv):
            if piv[k] >> c & 1:
                piv[k] ^= r
        piv[c] = r
    sol = 0
    for c, r in piv.items():
        if r >> n & 1:
            sol |= 1 << c
    return sol, len(piv)


def triangular(case):
    j = case["observations"][0]["json"]
    W = j["width"]
    probes = j["probes"]
    bit = lambda v, i: v >> i & 1
    model = []   # per output bit: (const, linear mask, pair or None)
    for i in range(W):
        pairs = [None] if i < 2 else list(itertools.combinations(range(i), 2))
        found = []
        for pr in pairs:
            rows, rhs = [], []
            for x, y in probes:
                t = bit(y, i) ^ bit(x, i)
                if pr:
                    t ^= bit(x, pr[0]) & bit(x, pr[1])
                rows.append(1 | ((x & ((1 << i) - 1)) << 1))
                rhs.append(t)
            sol, rank = gf2_solve(rows, rhs, i + 1)
            if sol is not None:
                found.append((pr, sol, rank))
        assert len(found) == 1, (i, len(found))
        pr, sol, rank = found[0]
        assert rank == i + 1, (i, rank)
        model.append((sol & 1, sol >> 1, pr))

    def invert(y):
        x = 0
        for i in range(W):
            v = bit(y, i) ^ model[i][0] ^ (bin(x & model[i][1]).count("1") & 1)
            if model[i][2]:
                v ^= bit(x, model[i][2][0]) & bit(x, model[i][2][1])
            x |= v << i
        return x
    for x, y in probes:
        assert invert(y) == x
    raw = b"".join(invert(y).to_bytes(3, "little") for y in j["target"])
    msg = raw.rstrip(b"\0").decode("ascii")
    assert hashlib.sha256(msg.encode()).hexdigest() == j["answer_sha256"], msg
    return msg


def spectrum(case):
    j = case["observations"][0]["json"]
    n = len(j["costs"])
    m = cp_model.CpModel()
    c = [m.NewIntVar(0, 3, "c%d" % i) for i in range(n)]
    for a, b in j["edges"]:
        m.Add(c[a] != c[b])
    cost = []
    for i in range(n):
        for k in range(4):
            lit = m.NewBoolVar("")
            m.Add(c[i] == k).OnlyEnforceIf(lit); m.Add(c[i] != k).OnlyEnforceIf(lit.Not())
            cost.append(j["costs"][i][k] * lit)
    total = sum(cost)
    m.Minimize(total)
    sv = cp_model.CpSolver(); sv.parameters.num_workers = 8
    assert sv.Solve(m) == cp_model.OPTIMAL
    best = int(sv.ObjectiveValue())
    m.ClearObjective()
    m.Add(total == best)
    for i in range(n):
        m.Minimize(c[i])
        assert sv.Solve(m) == cp_model.OPTIMAL
        m.Add(c[i] == int(sv.Value(c[i])))
    m.ClearObjective()
    assert sv.Solve(m) == cp_model.OPTIMAL
    vec = [sv.Value(v) for v in c]
    assert sum(j["costs"][i][vec[i]] for i in range(n)) == best
    assert all(vec[a] != vec[b] for a, b in j["edges"])
    return "%d|%s" % (best, "".join(map(str, vec)))


SOLVERS = [triangular, spectrum]
