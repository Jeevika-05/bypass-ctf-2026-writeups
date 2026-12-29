# Two couriers: lockstep DP over (row1, row2) on each anti-diagonal
def solve(rec):
    g = rec["data"]["grid"]
    R, C, MOD = len(g), len(g[0]), 10**9 + 7
    cur = {(0, 0): (g[0][0], 1)}
    for k in range(1, R + C - 1):
        nxt = {}
        for (a, b), (v, c) in cur.items():
            for da in (0, 1):
                for db in (0, 1):
                    x, y = a + da, b + db
                    p, q = k - x, k - y
                    if not (x < R and y < R and 0 <= p < C and 0 <= q < C):
                        continue
                    if g[x][p] is None or g[y][q] is None or (x == y and k != R + C - 2):
                        continue
                    w = v + g[x][p] + (g[y][q] if x != y else 0)
                    old = nxt.get((x, y))
                    if old is None or w > old[0]:
                        nxt[x, y] = (w, c % MOD)
                    elif w == old[0]:
                        nxt[x, y] = (w, (old[1] + c) % MOD)
        cur = nxt
    return list(cur[R - 1, R - 1])
