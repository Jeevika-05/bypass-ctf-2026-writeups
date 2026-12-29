# Stage 4: smallest job-shop dispatch and quadratic clock fitting
import hashlib, itertools, json
from fractions import Fraction

# record 0: branch and bound in lexicographic order, so the first best sequence wins ties
jobs = json.load(open("stage04/r0/job-shop.json"))["jobs"]
tail = [[sum(d for _, d in job[k:]) for k in range(4)] for job in jobs]
best = [10 ** 9, None]


def dfs(nxt, jr, mr, seq):
    if len(seq) == 15:
        if max(jr) < best[0]:
            best[:] = [max(jr), seq]
        return
    bound = max(jr[j] + tail[j][nxt[j]] for j in range(5))
    for m in range(3):
        bound = max(bound, mr[m] + sum(d for j in range(5) for x, d in jobs[j][nxt[j]:] if x == m))
    if bound >= best[0]:
        return
    for j in range(5):
        if nxt[j] < 3:
            m, d = jobs[j][nxt[j]]
            end = max(jr[j], mr[m]) + d
            dfs(nxt[:j] + (nxt[j] + 1,) + nxt[j + 1:], jr[:j] + (end,) + jr[j + 1:],
                mr[:m] + (end,) + mr[m + 1:], seq + (j,))


dfs((0,) * 5, (0,) * 5, (0,) * 3, ())
ans0 = f"{best[0]}|" + ",".join(map(str, best[1]))
print(ans0)

# record 1: RANSAC over exact quadratics
j = json.load(open("stage04/r1/observations.json"))


def fit(channel):
    pts = [(t, y) for c, t, y in j["tie_points"] if c == channel]
    best = (0, None)
    for (x1, y1), (x2, y2), (x3, y3) in itertools.combinations(pts, 3):
        if len({x1, x2, x3}) < 3:
            continue
        a = Fraction(Fraction(y3 - y1, x3 - x1) - Fraction(y2 - y1, x2 - x1), x3 - x2)
        b = Fraction(y2 - y1, x2 - x1) - a * (x1 + x2)
        c = y1 - a * x1 * x1 - b * x1
        if a <= 0 or any(v.denominator != 1 for v in (a, b, c)):
            continue
        a, b, c = int(a), int(b), int(c)
        n = sum(a * t * t + b * t + c == y for t, y in pts)
        if n > best[0]:
            best = (n, (a, b, c))
    print("channel", channel, "inliers", best[0], "of", len(pts), best[1])
    return best[1]


refs = []
for channel, local in j["targets"]:
    a, b, c = fit(channel)
    (t,) = [t for t in range(100000) if a * t * t + b * t + c == local]
    refs.append(t)
ans1 = ",".join(map(str, refs))
assert hashlib.sha256(ans1.encode()).hexdigest() == j["answer_sha256"]
print(ans1)
open("prev_s5.txt", "w", newline="").write(ans0 + "\n" + ans1)
