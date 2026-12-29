"""L29: orbit of an affine GF(2) map. Result = [first repeated state, its earliest index, cycle length]."""


def solve(puzzle):
    d = puzzle["data"]
    masks, bias = d["masks"], d["bias"]

    def step(s):
        return sum(((bin(s & m).count("1") & 1) ^ (bias >> i & 1)) << i for i, m in enumerate(masks))
    s, seen, i = d["initial"], {}, 0
    while s not in seen:
        seen[s] = i
        s, i = step(s), i + 1
    return [s, seen[s], i - seen[s]]
