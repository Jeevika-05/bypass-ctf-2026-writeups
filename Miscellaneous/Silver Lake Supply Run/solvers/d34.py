# Crate dominoes: broken-profile DP with domino count
def solve(rec):
    d = rec["data"]; W = d["weights"]; R, C = len(W), len(W[0]); K = d["dominoes"]; MOD = 10**9 + 7
    blocked = {tuple(x) for x in d["blocked"]}
    st = {(0, 0): (0, 1)}  # (profile of the next C cells, dominoes) -> (score, ways)
    for r in range(R):
        for c in range(C):
            nxt = {}
            def put(k, v, n):
                o = nxt.get(k)
                if o is None or v > o[0]: nxt[k] = (v, n % MOD)
                elif v == o[0]: nxt[k] = (v, (o[1] + n) % MOD)
            for (mask, k), (v, n) in st.items():
                if mask & 1: put((mask >> 1, k), v, n); continue
                put((mask >> 1, k), v, n)
                if (r, c) in blocked or k == K: continue
                if c + 1 < C and not mask & 2 and (r, c + 1) not in blocked:
                    put(((mask | 2) >> 1, k + 1), v + W[r][c] + W[r][c+1], n)
                if r + 1 < R and (r + 1, c) not in blocked:
                    put(((mask >> 1) | 1 << (C - 1), k + 1), v + W[r][c] + W[r+1][c], n)
            st = nxt
    vals = [x for (m, k), x in st.items() if k == K]
    best = max(v for v, _ in vals)
    return [best, sum(n for v, n in vals if v == best) % MOD]
