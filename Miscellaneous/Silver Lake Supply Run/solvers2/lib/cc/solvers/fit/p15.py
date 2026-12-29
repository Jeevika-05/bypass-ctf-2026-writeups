"""L15: weighted model count; enumerate 2^14 assignments. Weight = product of weights of true variables."""


def solve(puzzle):
    d = puzzle["data"]
    n, clauses, w = d["variables"], d["clauses"], d["true_weights"]
    count = total = 0
    for m in range(1 << n):
        if all(any(((m >> (abs(l) - 1)) & 1) == (1 if l > 0 else 0) for l in c) for c in clauses):
            count += 1
            p = 1
            for i in range(n):
                if m >> i & 1:
                    p *= w[i]
            total += p
    return [count, total]
