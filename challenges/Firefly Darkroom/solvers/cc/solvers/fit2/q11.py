"""Batch 11: sparse quadratic over F257 with false observations (RANSAC) and weighted CKY parse with lexicographic tie-break."""
import hashlib, itertools, random

P = 257


def solve_mod(rows, rhs):
    n = len(rows[0])
    m = [r[:] + [v] for r, v in zip(rows, rhs)]
    for c in range(n):
        piv = next((r for r in range(c, len(m)) if m[r][c] % P), None)
        if piv is None:
            return None
        m[c], m[piv] = m[piv], m[c]
        inv = pow(m[c][c], -1, P)
        m[c] = [x * inv % P for x in m[c]]
        for r in range(len(m)):
            if r != c and m[r][c]:
                f = m[r][c]
                m[r] = [(x - f * y) % P for x, y in zip(m[r], m[c])]
    return [m[i][n] for i in range(n)]


def sparse(case):
    j = case["observations"][0]["json"]
    pairs = list(itertools.combinations(range(7), 2))

    def feat(x):
        return [1] + list(x) + [x[a] * x[b] % P for a, b in pairs]
    F = [feat(x) for x, _ in j["probes"]]
    Y = [y for _, y in j["probes"]]
    rng = random.Random(11)
    for _ in range(200000):
        idx = rng.sample(range(len(F)), 29)
        sol = solve_mod([F[i] for i in idx], [Y[i] for i in idx])
        if sol is None:
            continue
        bad = sum(sum(c * f for c, f in zip(sol, F[i])) % P != Y[i] for i in range(len(F)))
        if bad == 18 and sum(1 for c in sol[8:] if c) == 8:
            ans = ",".join(map(str, sol))
            if hashlib.sha256(ans.encode()).hexdigest() == j["answer_sha256"]:
                return ans
            print("  sha mismatch for", ans)
    raise ValueError("not found")


def parse(case):
    j = case["observations"][0]["json"]
    t, root = j["terminals"], j["root"]
    syms = j["symbols"]
    n = len(t)
    rules = {}
    for p, l, r, c in j["rules"]:
        rules.setdefault(p, []).append((l, r, c))
    best = {}
    for i, a in enumerate(t):
        for s in syms:
            best[(i, i + 1, s)] = (j["leaf_costs"][s][a], "%s(%d)" % (s, a))
    for ln in range(2, n + 1):
        for i in range(n - ln + 1):
            k = i + ln
            for s in syms:
                cands = []
                for l, r, c in rules.get(s, []):
                    for m in range(i + 1, k):
                        L, R = best.get((i, m, l)), best.get((m, k, r))
                        if L and R:
                            cands.append((c + L[0] + R[0], "%s(%s,%s)" % (s, L[1], R[1])))
                if cands:
                    best[(i, k, s)] = min(cands)
    cost, tree = best[(0, n, root)]
    return "%d|%s" % (cost, tree)


SOLVERS = [sparse, parse]
