"""Batch 2: twin polynomial pairs (same method as the sum/product/Berlekamp-Welch solver) and a Viterbi decode."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common


def twin(case):
    d = case["observations"][0]["json"]
    return common.load("twin").solve({"evidence": [{"json": d}]})


def viterbi(case):
    j = case["observations"][0]["json"]
    S, T, E, obs = len(j["states"]), j["transition_cost"], j["emission_cost"], j["observations"]
    INF = float("inf")
    n = len(obs)
    # best[t][s] = minimal cost of the suffix t..n-1 given state s at t (including emission at t), with terminal constraint
    best = [[INF] * S for _ in range(n + 1)]
    for s in range(S):
        best[n - 1][s] = E[s][obs[n - 1]] + (0 if s == j["terminal"] else INF)
    for t in range(n - 2, -1, -1):
        for s in range(S):
            best[t][s] = E[s][obs[t]] + min(T[s][u] + best[t + 1][u] for u in range(S))
    first = min(range(S), key=lambda s: (T[j["start"]][s] + best[0][s], s))
    cost = T[j["start"]][first] + best[0][first]
    path = [first]
    for t in range(1, n):
        p = path[-1]
        target = best[t - 1][p] - E[p][obs[t - 1]]
        path.append(min(u for u in range(S) if T[p][u] + best[t][u] == target))
    return "%d|%s" % (cost, "".join(j["states"][s] for s in path))


SOLVERS = [twin, viterbi]
