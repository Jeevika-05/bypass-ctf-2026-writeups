"""Note 13: weighted edit distance with lexicographically smallest operation string."""
from functools import lru_cache


def solve(page):
    j = page["evidence"][0]["json"]
    A, B, S, D, I = j["first"], j["second"], j["substitution"], j["deletion"], j["insertion"]

    @lru_cache(maxsize=None)
    def best(i, k):
        if i == len(A) and k == len(B):
            return (0, "")
        options = []
        if i < len(A):
            c, s = best(i+1, k)
            options.append((c + D[A[i]], "D" + s))
        if k < len(B):
            c, s = best(i, k+1)
            options.append((c + I[B[k]], "I" + s))
        if i < len(A) and k < len(B):
            c, s = best(i+1, k+1)
            options.append((c + S[A[i]][B[k]], "M" + s))
        return min(options)

    cost, ops = best(0, 0)
    return "%d|%s" % (cost, ops)
