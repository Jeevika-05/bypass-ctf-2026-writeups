# Quarantine camps: broken-row bitmask DP for max-weight independent set on a grid
def solve(rec):
    g = rec["data"]["grid"]; W = len(g[0]); MOD = 10**9 + 7
    masks = [m for m in range(1 << W) if not m & (m << 1)]
    prev = {0: (0, 1)}
    for row in g:
        cur = {}
        for m in masks:
            if any(m >> j & 1 and row[j] is None for j in range(W)): continue
            s = sum(row[j] for j in range(W) if m >> j & 1)
            vals = [(v, c) for pm, (v, c) in prev.items() if not pm & m]
            best = max(v for v, _ in vals)
            cur[m] = (best + s, sum(c for v, c in vals if v == best) % MOD)
        prev = cur
    best = max(v for v, _ in prev.values())
    return [best, sum(c for v, c in prev.values() if v == best) % MOD]
