"""Note 6: invertible affine map on 20 bits learnt from noisy traces (consensus over GF(2))."""
import random


def solve_gf2(equations, unknowns):
    """equations are ints: bit0..unknowns-1 coefficients, bit 'unknowns' right-hand side."""
    pivots = {}
    for eq in equations:
        for c, row in pivots.items():
            if eq >> c & 1:
                eq ^= row
        low = eq & ((1 << unknowns) - 1)
        if not low:
            continue
        c = (low & -low).bit_length() - 1
        for k in pivots:
            if pivots[k] >> c & 1:
                pivots[k] ^= eq
        pivots[c] = eq
    if len(pivots) < unknowns:
        return None
    return sum((pivots[c] >> unknowns & 1) << c for c in range(unknowns))


def solve(page):
    ev = {e["name"]: e["json"] for e in page["evidence"]}
    cal = ev["binary-calibration.json"]
    w, traces = cal["width"], cal["traces"]
    rng = random.Random(1)
    models = []
    for bit in range(w):
        rows = [x | 1 << w | (y >> bit & 1) << (w + 1) for x, y in traces]
        errors = lambda s: sum(bin((r & ((2 << w) - 1)) & s).count("1") & 1 != r >> (w + 1) for r in rows)
        best = (len(rows), 0)
        for attempt in range(20000):
            s = solve_gf2(rng.sample(rows, w + 1), w + 1)
            if s is None:
                continue
            e = errors(s)
            if e < best[0]:
                best = (e, s)
            if best[0] < len(rows) // 8:
                break
        models.append(best[1])
    encode = lambda x: sum((bin((x | 1 << w) & m).count("1") & 1) << b for b, m in enumerate(models))
    inverse = {encode(x): x for x in range(1 << w)}
    assert len(inverse) == 1 << w
    blocks = cal["capture"]
    return ",".join("%05x" % inverse[y] for y in blocks)
