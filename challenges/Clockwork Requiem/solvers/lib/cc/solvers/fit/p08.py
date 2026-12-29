"""L08: exact minimum sum of products (terms, then literals, then lexicographic sorted terms), don't-cares free."""
import itertools


def solve(puzzle):
    d = puzzle["data"]
    n = d["variables"]
    on, dc = set(d["true_minterms"]), set(d["dont_care"])
    allowed = on | dc

    def covers(term):
        out = set()
        for m in range(1 << n):
            bits = format(m, "0%db" % n)
            if all(t == "-" or t == b for t, b in zip(term, bits)):
                out.add(m)
        return out

    terms = {}
    for term in map("".join, itertools.product("01-", repeat=n)):
        c = covers(term)
        if c <= allowed and c & on:
            terms[term] = frozenset(c & on)
    lits = lambda t: sum(ch != "-" for ch in t)
    for k in range(1, len(on) + 1):
        best = None

        def dfs(chosen, left):
            nonlocal best
            if not left:
                key = (sum(lits(t) for t in chosen), sorted(chosen))
                if best is None or key < best:
                    best = key
                return
            if len(chosen) == k:
                return
            m = min(left)
            for t, c in terms.items():
                if m in c and t not in chosen:
                    dfs(chosen + [t], left - c)
        dfs([], frozenset(on))
        if best:
            return [k, best[0], best[1]]
