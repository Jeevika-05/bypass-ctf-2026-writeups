import itertools
from fractions import Fraction


def ray_intersection(p1, d1, p2, d2):
    """Solve p1 + t1*d1 = p2 + t2*d2 for t1,t2 using least-squares-ish exact
    approach: use 2 of the 3 coordinate equations (pick the pair giving a
    non-singular 2x2 system), solve exactly, verify 3rd, require integer X
    and t1,t2 >= 0."""
    best = None
    for c1, c2 in itertools.combinations(range(3), 2):
        # d1[c1]*t1 - d2[c1]*t2 = p2[c1]-p1[c1]
        # d1[c2]*t1 - d2[c2]*t2 = p2[c2]-p1[c2]
        a1, b1 = d1[c1], -d2[c1]
        a2, b2 = d1[c2], -d2[c2]
        rhs1 = p2[c1] - p1[c1]
        rhs2 = p2[c2] - p1[c2]
        det = a1 * b2 - a2 * b1
        if det == 0:
            continue
        t1 = Fraction(rhs1 * b2 - rhs2 * b1, det)
        t2 = Fraction(a1 * rhs2 - a2 * rhs1, det)
        c3 = 3 - c1 - c2
        lhs3 = p1[c3] + t1 * d1[c3]
        rhs3 = p2[c3] + t2 * d2[c3]
        if lhs3 != rhs3:
            continue
        if t1 < 0 or t2 < 0:
            continue
        X = [p1[i] + t1 * d1[i] for i in range(3)]
        if not all(x.denominator == 1 for x in X):
            continue
        return tuple(int(x) for x in X)
    return None


def on_ray(X, p, d):
    # find t such that p + t*d == X (componentwise), t>=0
    ts = []
    for i in range(3):
        if d[i] == 0:
            if X[i] != p[i]:
                return False
            continue
        ts.append(Fraction(X[i] - p[i], d[i]))
    if not ts:
        return True
    t0 = ts[0]
    if any(t != t0 for t in ts):
        return False
    return t0 >= 0


def find_cluster(rays, need, exclude=frozenset()):
    idxs = [i for i in range(len(rays)) if i not in exclude]
    for i, j in itertools.combinations(idxs, 2):
        rid1, p1, d1 = rays[i]
        rid2, p2, d2 = rays[j]
        X = ray_intersection(p1, d1, p2, d2)
        if X is None:
            continue
        matches = [k for k in idxs if on_ray(X, rays[k][1], rays[k][2])]
        if len(matches) >= need:
            return X, set(matches)
    return None


def solve(data):
    d = data if 'rays' in data else data['observations.json']
    rays = [(rid, tuple(p), tuple(dr)) for rid, p, dr in d['rays']]

    res = find_cluster(rays, 18)
    assert res is not None, "no true cluster found"
    X, true_idx = res

    all_ids = {r[0] for r in rays}
    true_ids = {rays[i][0] for i in true_idx}
    non_true_ids = all_ids - true_ids

    ans = f"{X[0]},{X[1]},{X[2]}|" + ",".join(sorted(non_true_ids))
    return ans
