"""L25: shortest (lexicographically first) distinguishing word for every state pair of a Moore machine, else null."""
from collections import deque


def solve(puzzle):
    d = puzzle["data"]
    T, out = d["transition"], d["output"]
    n = len(out)
    res = []
    for i in range(n):
        for j in range(i + 1, n):
            seen, q, ans = {(i, j)}, deque([(i, j, "")]), None
            while q:
                a, b, w = q.popleft()
                if out[a] != out[b]:
                    ans = w
                    break
                for bit in (0, 1):
                    nxt = (T[a][bit], T[b][bit])
                    if nxt not in seen:
                        seen.add(nxt)
                        q.append((nxt[0], nxt[1], w + str(bit)))
            res.append(ans)
    return res
