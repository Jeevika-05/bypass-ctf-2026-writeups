# Forbidden dispatch strings: prefix automaton + matrix power
def solve(rec):
    d = rec["data"]; A = d["alphabet"]; bad = d["forbidden"]; L = d["length"]; MOD = 10**9 + 7
    states = sorted({w[:i] for w in bad for i in range(len(w))}, key=len); idx = {s: i for i, s in enumerate(states)}
    n = len(states); M = [[0] * n for _ in range(n)]
    for s in states:
        if any(w in s for w in bad): continue
        for ch in A:
            t = s + ch
            if any(t.endswith(w) for w in bad): continue
            while t not in idx: t = t[1:]
            M[idx[s]][idx[t]] += 1
    def mul(X, Y):
        cols = list(zip(*Y))
        return [[sum(a * b for a, b in zip(r, c)) % MOD for c in cols] for r in X]
    v = [[int(i == idx[""]) for i in range(n)]]
    while L:
        if L & 1: v = mul(v, M)
        M = mul(M, M); L >>= 1
    return sum(v[0]) % MOD
