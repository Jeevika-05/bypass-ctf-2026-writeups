# Bridge opening schedule: add edges in time order, union-find per query.
# The wording allows two readings of "schedule", so both are offered; the digest picks one.
from types import SimpleNamespace
def solve(rec):
    d = rec["data"]; E, sch, n = d["edges"], d["schedule"], d["nodes"]
    def answer(order):
        out = []
        for a, b in d["queries"]:
            p = list(range(n))
            def find(x):
                while p[x] != x: p[x] = p[p[x]]; x = p[x]
                return x
            t = 0 if a == b else None
            for step, j in enumerate(order, 1):
                if t is not None: break
                p[find(E[j][0])] = find(E[j][1])
                if find(a) == find(b): t = step
            out.append(t)
        return out
    by_time = list(sch)                                          # schedule[t] = edge index
    by_edge = sorted(range(len(E)), key=lambda j: sch[j])        # schedule[j] = time position of edge j
    return SimpleNamespace(options=[answer(by_edge), answer(by_time)])
