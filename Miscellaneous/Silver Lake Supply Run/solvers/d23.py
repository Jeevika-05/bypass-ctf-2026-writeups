# Supply game: Grundy values; count moves (heap, option) that reach xor 0
def solve(rec):
    games = rec["data"]["games"]; g = [0]
    def options(n):
        for r in (1, 4, 7):
            if n >= r: yield g[n - r]
        for a in range(1, n - 1): yield g[a] ^ g[n - 1 - a]
    for n in range(1, max(map(max, games)) + 1):
        s = set(options(n)); m = 0
        while m in s: m += 1
        g.append(m)
    out = []
    for heaps in games:
        x = 0
        for h in heaps: x ^= g[h]
        out.append([x, sum(o == x ^ g[h] for h in heaps for o in options(h))])
    return out
