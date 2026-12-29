"""Batch 3: scrambled-bus reversible VM and predicate machine."""
import itertools

NAMES = ["XOR", "ADD", "ROL", "SWAP", "MIX", "MUL", "XORMIX"]


def rol8(x, k):
    k %= 8
    return ((x << k) | (x >> (8 - k))) & 255


def fwd(name, r, a, b):
    if name == "XOR":
        r[a] ^= b & 255
    elif name == "ADD":
        r[a] = (r[a] + b) & 255
    elif name == "ROL":
        r[a] = rol8(r[a], b)
    elif name == "SWAP":
        r[a], r[b] = r[b], r[a]
    elif name == "MIX":
        r[a] = (r[a] + r[b]) & 255
    elif name == "MUL":
        r[a] = (r[a] * ((b | 1) & 255)) & 255
    elif name == "XORMIX":
        r[a] ^= r[b]


def inv(name, r, a, b):
    if name == "XOR":
        r[a] ^= b & 255
    elif name == "ADD":
        r[a] = (r[a] - b) & 255
    elif name == "ROL":
        r[a] = rol8(r[a], -b)
    elif name == "SWAP":
        r[a], r[b] = r[b], r[a]
    elif name == "MIX":
        r[a] = (r[a] - r[b]) & 255
    elif name == "MUL":
        r[a] = (r[a] * pow((b | 1) & 255, -1, 256)) & 255
    elif name == "XORMIX":
        r[a] ^= r[b]


def oracle(case):
    cal = case["observations"][0]["json"]["compound_traces"]
    prog = case["observations"][1]["json"]
    codes = sorted({i[0] for t in cal for i in t["instructions"]})
    assert len(codes) == 7
    hits = []
    for perm_ops in itertools.permutations(NAMES):
        op = dict(zip(codes, perm_ops))
        slot = None
        cands = [set(range(20)) for _ in range(20)]
        ok = True
        for t in cal:
            r = list(bytes.fromhex(t["before"]))
            for code, a, b in t["instructions"]:
                fwd(op[code], r, a, b)
            ex = bytes.fromhex(t["exported_after"])
            for s in range(20):
                cands[s] = {c for c in cands[s] if r[c] == ex[s]}
                if not cands[s]:
                    ok = False
                    break
            if not ok:
                break
        if ok:
            hits.append((op, cands))
    # keep models whose slot candidates admit a unique permutation
    good = []
    for op, cands in hits:
        if all(len(c) == 1 for c in cands) and len({next(iter(c)) for c in cands}) == 20:
            good.append((op, [next(iter(c)) for c in cands]))
    assert len(good) == 1, (len(hits), len(good))
    op, perm = good[0]
    terminal = bytes.fromhex(prog["exported_terminal"])
    r = [0] * 20
    for s in range(20):
        r[perm[s]] = terminal[s]
    for code, a, b in reversed(prog["instructions"]):
        inv(op[code], r, a, b)
    return "%s|%s|%s" % (bytes(r).hex(), ",".join(map(str, perm)),
                         ",".join("%d:%s" % (c, op[c]) for c in sorted(op)))


def predicate(case):
    j = case["observations"][0]["json"]
    codes = sorted({i[0] for _, prog, _ in j["probes"] for i in prog} | {i[0] for i in j["program"]})
    assert len(codes) == 4, codes

    def step(r, m, a, b, c, backward=False):
        if r[b] % m < r[c] % m:
            r[a] = (r[a] - r[b]) & 255 if backward else (r[a] + r[b]) & 255
        else:
            r[a] ^= r[c]
    found = []
    for mods in itertools.permutations([3, 5, 7, 11]):
        mm = dict(zip(codes, mods))
        ok = True
        for init, prog, final in j["probes"]:
            r = list(init)
            for code, a, b, c in prog:
                step(r, mm[code], a, b, c)
            if r != final:
                ok = False
                break
        if ok:
            found.append(mm)
    assert len(found) == 1, found
    mm = found[0]
    r = list(j["terminal"])
    for code, a, b, c in reversed(j["program"]):
        step(r, mm[code], a, b, c, backward=True)
    return bytes(r).hex()


SOLVERS = [oracle, predicate]
