"""Note 10: recover the operator bijection of a postfix calculator by trying all 720."""
import itertools, zlib

OPS = {
    "ADD": lambda a, b: (a + b) & 255,
    "SUB": lambda a, b: (a - b) & 255,
    "MUL": lambda a, b: (a * b) & 255,
    "XOR": lambda a, b: a ^ b,
    "ROL": lambda a, b: ((a << (b % 8)) | (a >> (8 - b % 8))) & 255,
    "MIX": lambda a, b: (3 * a + 5 * b) & 255,
}


def evaluate(expression, table):
    stack = []
    for token in expression:
        if isinstance(token, int):
            stack.append(token)
        else:
            b, a = stack.pop(), stack.pop()
            stack.append(table[token](a, b))
    assert len(stack) == 1
    return stack[0]


def solve(page):
    d = page["evidence"][0]["json"]
    tags = sorted(d["operators"])
    found = []
    for names in itertools.permutations(OPS):
        table = {t: OPS[n] for t, n in zip(tags, names)}
        wrong = sum(evaluate(c["expression"], table) != c["result"] for c in d["calibration"])
        if wrong == d["faults"]:
            data = bytes(evaluate(e, table) for e in d["program"])
            if zlib.crc32(data) == d["crc32"]:
                found.append("%s|%s" % (data.decode("ascii"),
                                        ",".join("%s:%s" % p for p in zip(tags, names))))
    assert len(found) == 1, found
    return found[0]
