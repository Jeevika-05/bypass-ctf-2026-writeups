import itertools
from fractions import Fraction


def solve_affine3(pts):
    # pts: list of 3 ((x1,y1),(x2,y2)). Solve X = a*x1+b*y1+e, Y = c*x1+d*y1+f
    # using exact fraction arithmetic (3x3 linear solves), return None if singular.
    M = [[x1, y1, 1] for (x1, y1), _ in pts]

    def solve3(M, rhs):
        # Cramer's rule with Fractions
        def det3(m):
            return (m[0][0]*(m[1][1]*m[2][2]-m[1][2]*m[2][1])
                    - m[0][1]*(m[1][0]*m[2][2]-m[1][2]*m[2][0])
                    + m[0][2]*(m[1][0]*m[2][1]-m[1][1]*m[2][0]))
        D = det3(M)
        if D == 0:
            return None
        out = []
        for col in range(3):
            Mi = [row[:] for row in M]
            for r in range(3):
                Mi[r][col] = rhs[r]
            out.append(Fraction(det3(Mi), D))
        return out

    Mf = [[Fraction(v) for v in row] for row in M]
    rX = [pt2[0] for _, pt2 in pts]
    rY = [pt2[1] for _, pt2 in pts]
    sol_x = solve3(Mf, rX)
    if sol_x is None:
        return None
    sol_y = solve3(Mf, rY)
    return sol_x, sol_y  # (a,b,e),(c,d,f)


def fit_frame(cal_pts, need=13):
    """cal_pts: list of (id, (x1,y1), (x2,y2)). Try triples until find a model
    with >= need exact-integer matches."""
    n = len(cal_pts)
    idxs = list(range(n))
    for combo in itertools.combinations(idxs, 3):
        pts3 = [(cal_pts[i][1], cal_pts[i][2]) for i in combo]
        sol = solve_affine3(pts3)
        if sol is None:
            continue
        (a, b, e), (c, d, f) = sol
        # require integer coefficients (integral affine map)
        if not all(v.denominator == 1 for v in (a, b, e, c, d, f)):
            continue
        a, b, e, c, d, f = (int(v) for v in (a, b, e, c, d, f))
        # invertible: determinant of [[a,b],[c,d]] != 0
        if a*d - b*c == 0:
            continue
        inliers = []
        for i, (cid, (x1, y1), (x2, y2)) in enumerate(cal_pts):
            if a*x1+b*y1+e == x2 and c*x1+d*y1+f == y2:
                inliers.append(i)
        if len(inliers) >= need:
            return (a, b, e, c, d, f), set(inliers)
    return None


def solve(files):
    d = files if 'calibration' in files else files['observations.json']
    cal = d['calibration']
    ranges = d['ranges']

    frames = {}
    for cid, fr, x1, y1, x2, y2 in cal:
        frames.setdefault(fr, []).append((cid, (x1, y1), (x2, y2)))

    models = {}
    false_cal_ids = []
    for fr, pts in frames.items():
        res = fit_frame(pts, need=13)
        assert res is not None, f"no model found for frame {fr}"
        model, inliers = res
        models[fr] = model
        for i, (cid, p1, p2) in enumerate(pts):
            if i not in inliers:
                false_cal_ids.append(cid)

    def to_global(fr, x, y):
        a, b, e, c, d, f = models[fr]
        return a*x+b*y+e, c*x+d*y+f

    # transform all ranges to global coords
    grng = []
    for rid, fr, x, y, d2 in ranges:
        gx, gy = to_global(fr, x, y)
        grng.append((rid, gx, gy, d2))

    # Multilateration: for a consistent set, (X-gx)^2+(Y-gy)^2=d2
    # Use pairs against a reference point to build linear system:
    # -2*gx*X -2*gy*Y + (X^2+Y^2) = d2 - gx^2 - gy^2
    # subtract eq_i - eq_ref to eliminate (X^2+Y^2):
    # 2*(gx_ref-gx_i)*X + 2*(gy_ref-gy_i)*Y = (d2_i - gx_i^2-gy_i^2) - (d2_ref-gx_ref^2-gy_ref^2)
    def try_ransac(entries, need, label):
        n = len(entries)
        best = None
        idxs = list(range(n))
        import random
        random.seed(0)
        tried = set()
        attempts = 0
        combos = list(itertools.combinations(idxs, 3))
        random.shuffle(combos)
        for combo in combos:
            attempts += 1
            if attempts > 20000:
                break
            ref = combo[0]
            rid0, gx0, gy0, d20 = entries[ref]
            rows = []
            rhs = []
            for j in combo[1:]:
                rid, gx, gy, d2 = entries[j]
                rows.append((2*(gx0-gx), 2*(gy0-gy)))
                rhs.append((d2 - gx*gx - gy*gy) - (d20 - gx0*gx0 - gy0*gy0))
            # solve 2x2
            (a1, b1), (a2, b2) = rows
            det = a1*b2 - a2*b1
            if det == 0:
                continue
            X = Fraction(rhs[0]*b2 - rhs[1]*b1, det)
            Y = Fraction(a1*rhs[1] - a2*rhs[0], det)
            if X.denominator != 1 or Y.denominator != 1:
                continue
            X, Y = int(X), int(Y)
            inliers = []
            for i, (rid, gx, gy, d2) in enumerate(entries):
                if (X-gx)**2 + (Y-gy)**2 == d2:
                    inliers.append(i)
            if len(inliers) >= need:
                if best is None or len(inliers) > len(best[2]):
                    best = (X, Y, set(inliers))
                if len(inliers) == need:
                    break
        return best

    true_beacon = try_ransac(grng, 24, 'true')
    assert true_beacon is not None, "no true beacon found"
    tx, ty, true_inliers = true_beacon

    true_ids = {grng[i][0] for i in true_inliers}
    all_ids = {r[0] for r in grng}
    non_true_ids = all_ids - true_ids

    ans = f"{tx},{ty}|" + ",".join(sorted(false_cal_ids)) + "|" + ",".join(sorted(non_true_ids))
    return ans
