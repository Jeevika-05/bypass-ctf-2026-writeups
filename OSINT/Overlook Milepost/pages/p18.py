"""Note 18: locate a walk on a terrain map (unknown start and compass symmetry, 7 false readings)."""
import hashlib


def solve(page):
    j = page["evidence"][0]["json"]
    base, moves, obs = j["base"], j["moves"], j["observations"]
    H, W = len(base), len(base[0])
    V = [(0, -1), (1, 0), (0, 1), (-1, 0)]
    hits = set()
    for r in range(4):
        for f in (1, -1):
            for sy in range(H):
                for sx in range(W):
                    x, y, path = sx, sy, [(sx, sy)]
                    for m in moves:
                        dx, dy = V[(r + f*m) % 4]
                        x, y = x+dx, y+dy
                        if not (0 <= x < W and 0 <= y < H):
                            break
                        path.append((x, y))
                    else:
                        if sum(base[b][a] != o for (a, b), o in zip(path, obs)) == 7:
                            hits.add("%d,%d|%d,%d" % ((sx, sy) + (x, y)))
    assert len(hits) == 1, hits
    answer = hits.pop()
    assert hashlib.sha256(answer.encode()).hexdigest() == j["answer_sha256"]
    return answer
