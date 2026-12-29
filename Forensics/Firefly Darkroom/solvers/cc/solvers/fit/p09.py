"""L09: SAT with fixed variables; enumerate the 2^(n - fixed) completions and require a unique model."""
import itertools


def solve(puzzle):
    d = puzzle["data"]
    n, clauses, fixed = d["variables"], d["clauses"], dict((i, v) for i, v in d["fixed"])
    free = [i for i in range(n) if i not in fixed]
    sols = []
    for bits in itertools.product((0, 1), repeat=len(free)):
        a = dict(fixed); a.update(zip(free, bits))
        if all(any((a[abs(l) - 1] == 1) == (l > 0) for l in c) for c in clauses):
            sols.append([a[i] for i in range(n)])
            if len(sols) > 1:
                break
    assert len(sols) == 1, "models: %d" % len(sols)
    return sols[0]
