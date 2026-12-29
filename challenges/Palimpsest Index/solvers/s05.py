"""Solvers for record 5 puzzle types."""
import json
import zlib
from fractions import Fraction


def latent_channel(header, files):
    d = json.loads(files["automaton.json"])
    trans, emit, obs = d["transition_cost"], d["emission_cost"], d["observations"]
    n, inf = len(d["states"]), 10 ** 18
    # togo[t][s]: cost of observations t+1.. when the state at t is s
    togo = [[inf] * n for _ in obs]
    togo[-1][d["terminal"]] = 0
    for t in range(len(obs) - 2, -1, -1):
        for s in range(n):
            togo[t][s] = min(trans[s][j] + emit[j][obs[t + 1]] + togo[t + 1][j] for j in range(n))
    prev, path, total = d["start"], [], None
    for t, o in enumerate(obs):
        cost, j = min((trans[prev][j] + emit[j][o] + togo[t][j], j) for j in range(n))
        if total is None:
            total = cost
        path.append(j)
        prev = j
    return "%d|%s" % (total, "".join(d["states"][j] for j in path))


def fractional_press(header, files):
    d = json.loads(files["press.json"])
    alphabet, weights = d["alphabet"], d["weights"]
    total = sum(weights)
    x = Fraction(int(d["tag_hex"], 16), 2 ** d["denominator_power"])
    out = []
    for _ in range(d["length"]):
        scaled, low = x * total, 0
        for ch, w in zip(alphabet, weights):
            if scaled < low + w:
                break
            low += w
        out.append(ch)
        x = (scaled - low) / w
    message = "".join(out)
    assert zlib.crc32(message.encode()) == d["crc32"]
    return message


SOLVERS = {"Latent Channel": latent_channel, "Fractional Press": fractional_press}
