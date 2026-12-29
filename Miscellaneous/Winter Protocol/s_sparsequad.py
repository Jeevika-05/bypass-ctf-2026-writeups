import itertools
import random


def gauss_solve_mod(M, rhs, p):
    n = len(M)
    A = [row[:] + [rhs[i]] for i, row in enumerate(M)]
    for c in range(n):
        piv = next((r for r in range(c, n) if A[r][c] % p), None)
        if piv is None:
            return None
        A[c], A[piv] = A[piv], A[c]
        inv = pow(A[c][c], -1, p)
        A[c] = [(v * inv) % p for v in A[c]]
        for r in range(n):
            if r != c and A[r][c]:
                f = A[r][c]
                A[r] = [(a - f * b) % p for a, b in zip(A[r], A[c])]
    return [A[r][n] for r in range(n)]


def solve(data):
    d = data if 'probes' in data else data['observations.json']
    p = d['p']
    probes = d['probes']
    n_vars = len(probes[0][0])
    pairs = list(itertools.combinations(range(n_vars), 2))

    def feats(x):
        f = [1] + list(x)
        f += [x[i] * x[j] % p for i, j in pairs]
        return f

    F = [feats(x) for x, y in probes]
    Y = [y for x, y in probes]
    n_feat = len(F[0])

    N = len(probes)
    random.seed(0)
    idxs = list(range(N))
    best = None
    for attempt in range(5000):
        sample = random.sample(idxs, n_feat)
        M = [F[i] for i in sample]
        rhs = [Y[i] for i in sample]
        sol = gauss_solve_mod(M, rhs, p)
        if sol is None:
            continue
        inliers = [i for i in idxs if sum(a * b for a, b in zip(F[i], sol)) % p == Y[i]]
        if len(inliers) >= N - 18:
            best = sol
            break
    assert best is not None, "no consistent model found"
    const = best[0]
    linear = best[1:1 + n_vars]
    cross = best[1 + n_vars:]
    ans = ",".join(str(v) for v in [const] + list(linear) + list(cross))
    return ans
