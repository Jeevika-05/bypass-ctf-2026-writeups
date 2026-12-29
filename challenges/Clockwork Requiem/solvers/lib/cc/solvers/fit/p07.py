"""L07: exact probability that the last gate is true, by enumerating all 2^13 input assignments with integer weights."""
from fractions import Fraction

GATES = {
    "AND": lambda a, b: a & b, "OR": lambda a, b: a | b, "XOR": lambda a, b: a ^ b,
    "NAND": lambda a, b: 1 - (a & b), "NOR": lambda a, b: 1 - (a | b), "XNOR": lambda a, b: 1 - (a ^ b),
}


def solve(puzzle):
    d = puzzle["data"]
    p, edges, ops = d["input_true_numerators"], d["edges"], d["operations"]
    n = len(p)
    total = 0
    for m in range(1 << n):
        w = [(m >> i) & 1 for i in range(n)]
        weight = 1
        for i in range(n):
            weight *= p[i] if w[i] else 10 - p[i]
        for (a, b), op in zip(edges, ops):
            w.append(GATES[op](w[a], w[b]))
        if w[-1]:
            total += weight
    f = Fraction(total, 10 ** n)
    return [f.numerator, f.denominator]
