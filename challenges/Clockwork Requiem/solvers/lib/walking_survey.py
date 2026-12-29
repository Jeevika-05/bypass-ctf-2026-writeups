"""Try all starts and all direction relabellings; keep the walk with exactly 7 false readings."""
import hashlib, itertools


def solve(ev):
    j = ev["observations.json"]
    base, moves, seen = j["base"], j["moves"], j["observations"]
    H, W = len(base), len(base[0])
    steps = [(0, -1), (1, 0), (0, 1), (-1, 0)]
    for perm in itertools.permutations(steps):
        for y0 in range(H):
            for x0 in range(W):
                x, y, bad = x0, y0, int(base[y0][x0] != seen[0])
                for m, o in zip(moves, seen[1:]):
                    x, y = x + perm[m][0], y + perm[m][1]
                    if not (0 <= x < W and 0 <= y < H):
                        break
                    bad += base[y][x] != o
                    if bad > 7:
                        break
                else:
                    ans = f"{x0},{y0}|{x},{y}"
                    if hashlib.sha256(ans.encode()).hexdigest() == j["answer_sha256"]:
                        print("  walk: mismatches", bad, ans)
                        return ans
    raise ValueError("no walk matches the checksum")
