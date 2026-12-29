# Shelter approach: grid DP over (cell, direction, turns)
def solve(rec):
    g = rec["data"]["grid"]; K = rec["data"]["turns"]; R, C = len(g), len(g[0]); MOD = 10**9 + 7
    st = {(0, 0): {(None, 0): (g[0][0], 1)}}
    for s in range(R + C - 2):
        nxt = {}
        for (r, c), states in st.items():
            for (d, t), (v, n) in states.items():
                for nd, (x, y) in enumerate(((r + 1, c), (r, c + 1))):
                    if x >= R or y >= C or g[x][y] is None: continue
                    nt = t + (d is not None and nd != d)
                    if nt > K: continue
                    cell = nxt.setdefault((x, y), {}); w = v + g[x][y]; old = cell.get((nd, nt))
                    if old is None or w > old[0]: cell[nd, nt] = (w, n % MOD)
                    elif w == old[0]: cell[nd, nt] = (w, (old[1] + n) % MOD)
        st = nxt
    vals = [v for (d, t), v in st[R - 1, C - 1].items() if t == K]
    best = max(v for v, _ in vals)
    return [best, sum(n for v, n in vals if v == best) % MOD]
