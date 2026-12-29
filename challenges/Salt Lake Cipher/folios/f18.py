from common import *

f = load(18)

c = f["Integer Lifts"]
o = obs(c, "observations.json")
v = [int(t) for t in o["terminal"]]
for i, j, k in reversed(o["operations"]):
    assert i != j
    v[i] -= k * v[j] ** 2
check(c, ",".join(map(str, v)))

c = f["Latent Channel"]
o = obs(c, "automaton.json")
S, T, E = o["states"], o["transition_cost"], o["emission_cost"]
seq, start, end = o["observations"], o["start"], o["terminal"]
idx = lambda s: S.index(s) if isinstance(s, str) else s
start, end, n = idx(start), idx(end), len(S)
INF = float("inf")
# togo[t][i] = cheapest cost for steps t.. given predecessor i
togo = [[INF] * n for _ in range(len(seq))] + [[0 if i == end else INF for i in range(n)]]
for t in range(len(seq) - 1, -1, -1):
    for i in range(n):
        togo[t][i] = min(T[i][j] + E[j][seq[t]] + togo[t + 1][j] for j in range(n))
prev, path = start, ""
for t in range(len(seq)):
    j = min(j for j in range(n) if T[prev][j] + E[j][seq[t]] + togo[t + 1][j] == togo[t][prev])
    prev, path = j, path + S[j]
check(c, "%d|%s" % (togo[0][start], path))
