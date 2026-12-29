"""Solvers for record 11 puzzle types."""
import json


def binary_lattice(header, files):
    d = json.loads(files["binary-calibration.json"])
    width = d["width"]
    size = 1 << width
    masks, constants = [], 0
    for bit in range(width):
        score = [0] * size
        for x, y in d["traces"]:
            score[x] += -1 if y >> bit & 1 else 1
        h = 1
        while h < size:  # Walsh-Hadamard: score[mask] = agreement of parity(x&mask)
            for i in range(0, size, 2 * h):
                a, b = score[i:i + h], score[i + h:i + 2 * h]
                score[i:i + h] = [p + q for p, q in zip(a, b)]
                score[i + h:i + 2 * h] = [p - q for p, q in zip(a, b)]
            h *= 2
        best = max(range(size), key=lambda m: abs(score[m]))
        faults = (len(d["traces"]) - abs(score[best])) // 2
        assert faults <= d["max_faults_per_output_bit"], (bit, faults)
        masks.append(best)
        constants |= (score[best] < 0) << bit
    # Gauss-Jordan over GF(2): row = (mask over input bits, which output bits were XORed)
    rows = [(m, 1 << j) for j, m in enumerate(masks)]
    for c in range(width):
        piv = next(r for r in range(c, width) if rows[r][0] >> c & 1)
        rows[c], rows[piv] = rows[piv], rows[c]
        rows = [(m ^ rows[c][0], t ^ rows[c][1]) if r != c and m >> c & 1 else (m, t) for r, (m, t) in enumerate(rows)]
    out = []
    for y in d["capture"]:
        v = y ^ constants
        x = sum((bin(v & rows[i][1]).count("1") & 1) << i for i in range(width))
        out.append("%05x" % x)
    return ",".join(out)


def coupled_placement(header, files):
    d = json.loads(files["placement.json"])
    cost, dist, inter = d["placement"], d["distance"], d["interaction"]
    n = len(cost)
    best = [float("inf"), None, 0]
    low = min(dist[a][b] for a in range(n) for b in range(n) if a != b)

    def search(assign, used, total):
        i = len(assign)
        if i == n:
            if total < best[0]:
                best[:] = [total, list(assign), 1]
            elif total == best[0]:
                best[2] += 1
            return
        # lower bound for the unplaced instruments
        bound = total
        for k in range(i, n):
            options = [cost[k][s] + sum(inter[k][j] * dist[s][assign[j]] for j in range(i))
                       for s in range(n) if s not in used and cost[k][s] is not None]
            if not options:
                return
            bound += min(options) + low * sum(inter[k][j] for j in range(k + 1, n))
        if bound > best[0]:
            return
        for extra, s in sorted((cost[i][s] + sum(inter[i][j] * dist[s][assign[j]] for j in range(i)), s)
                               for s in range(n) if s not in used and cost[i][s] is not None):
            assign.append(s)
            used.add(s)
            search(assign, used, total + extra)
            used.discard(s)
            assign.pop()

    search([], set(), 0)
    assert best[2] == 1, best
    return "%s|%d" % (",".join(map(str, best[1])), best[0])


SOLVERS = {"Binary Lattice": binary_lattice, "Coupled Placement": coupled_placement}
