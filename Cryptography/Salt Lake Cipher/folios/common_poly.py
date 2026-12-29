"""Split two unlabelled polynomial streams from their sum and product."""
import sys
from common import *
sys.path.insert(0, ROOT)
from solve import berlekamp_welch, peval, pmul, padd, sqrt_mod, trim


def two_polys(pts, deg, bad, p):
    """pts = [(x, pair)]. Returns (smaller, larger, sorted corrupted x)."""
    data = [(x, (a + b) % p, a * b % p) for x, (a, b) in pts]
    S = berlekamp_welch([(x, s) for x, s, _ in data], deg, bad, p)
    T = berlekamp_welch([(x, t) for x, _, t in data], 2 * deg, bad, p)
    D = trim(padd(pmul(S, S, p), [-4 * v for v in T], p))
    n = (len(D) - 1) // 2
    e = [0] * (n + 1)
    e[n] = sqrt_mod(D[-1], p)[0]
    for k in range(n - 1, -1, -1):
        e[k] = (D[n + k] - sum(e[i] * e[n + k - i] for i in range(k + 1, n))) * pow(2 * e[n], -1, p) % p
    assert trim(pmul(e, e, p)) == D
    half = pow(2, -1, p)
    e += [0] * (deg + 1 - len(e))
    A, B = sorted([[(s + sg * d) * half % p for s, d in zip(S, e)] for sg in (1, -1)])
    wrong = sorted(x for x, s, t in data if peval(S, x, p) != s or peval(T, x, p) != t)
    assert len(wrong) == bad
    return A, B, wrong
