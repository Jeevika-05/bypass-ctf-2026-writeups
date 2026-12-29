"""L31: DFA word counts for lengths 1..45 modulo 1e9+7 (DP over states)."""


def solve(puzzle):
    d = puzzle["data"]
    T, acc, MOD = d["transition"], set(d["accepting"]), 1000000007
    cur = [0] * len(T)
    cur[0] = 1
    out = []
    for _ in range(45):
        nxt = [0] * len(T)
        for s, c in enumerate(cur):
            if c:
                for t in T[s]:
                    nxt[t] = (nxt[t] + c) % MOD
        cur = nxt
        out.append(sum(cur[s] for s in acc) % MOD)
    return out
