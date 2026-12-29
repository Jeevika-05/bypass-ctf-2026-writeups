"""L24: cycle type of B o A (cycle type is the same for A o B and for inverses); fixed points count as length 1."""


def solve(puzzle):
    A, B = puzzle["data"]["A"], puzzle["data"]["B"]
    p = [B[A[i]] for i in range(len(A))]
    seen, lens = set(), []
    for i in range(len(p)):
        if i not in seen:
            n, j = 0, i
            while j not in seen:
                seen.add(j); j = p[j]; n += 1
            lens.append(n)
    return sorted(lens)
