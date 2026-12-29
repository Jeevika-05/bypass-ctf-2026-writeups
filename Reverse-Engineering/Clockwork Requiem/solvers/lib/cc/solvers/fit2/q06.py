"""Batch 6: bin packing with incompatibilities (exact, lexicographic) and a 16-bit scrambled-opcode VM."""
import hashlib, itertools

M = 65536
NAMES = ["XOR", "ADD", "ROT", "SWAP", "MIX", "MUL", "ANDXOR"]


def cargo(case):
    j = case["observations"][0]["json"]
    w, cap = j["weights"], j["capacity"]
    n = len(w)
    bad = {(min(a, b), max(a, b)) for a, b in j["incompatibilities"]}
    for k in range(1, n + 1):
        sols = []

        def dfs(i, bins):
            if i == n:
                sols.append(sorted(tuple(b[0]) for b in bins))
                return
            for b in bins:
                if b[1] + w[i] <= cap and all((min(i, x), max(i, x)) not in bad for x in b[0]):
                    b[0].append(i); b[1] += w[i]
                    dfs(i + 1, bins)
                    b[0].pop(); b[1] -= w[i]
            if len(bins) < k:
                bins.append([[i], w[i]])
                dfs(i + 1, bins)
                bins.pop()
        dfs(0, [])
        sols = [s for s in sols if len(s) == k]
        if sols:
            best = min(sols)
            return "%d|%s" % (k, ";".join(",".join(map(str, c)) for c in best))


def rol(x, k):
    k %= 16
    return ((x << k) | (x >> (16 - k))) & 0xFFFF


def apply(name, r, a, b, back=False):
    if name == "XOR":
        r[a] ^= b & 0xFFFF
    elif name == "ADD":
        r[a] = (r[a] + (-b if back else b)) % M
    elif name == "ROT":
        r[a] = rol(r[a], -b if back else b)
    elif name == "SWAP":
        r[a], r[b] = r[b], r[a]
    elif name == "MIX":
        r[a] = (r[a] + (-r[b] if back else r[b])) % M
    elif name == "MUL":
        c = 2 * b + 1
        r[a] = (r[a] * (pow(c, -1, M) if back else c)) % M
    elif name == "ANDXOR":
        r[a] ^= r[b] & 0xFFF0


def halfword(case):
    j = case["observations"][0]["json"]
    codes = sorted({i[0] for _, prog, _ in j["probes"] for i in prog} | {i[0] for i in j["program"]})
    assert len(codes) == 7
    found = []
    for perm in itertools.permutations(NAMES):
        op = dict(zip(codes, perm))
        ok = True
        for init, prog, final in j["probes"]:
            r = list(init)
            for c, a, b in prog:
                apply(op[c], r, a, b)
            if r != final:
                ok = False
                break
        if ok:
            found.append(op)
    assert len(found) == 1, len(found)
    op = found[0]
    r = list(j["terminal"])
    for c, a, b in reversed(j["program"]):
        apply(op[c], r, a, b, back=True)
    ans = ",".join(map(str, r))
    assert hashlib.sha256(ans.encode()).hexdigest() == j["answer_sha256"]
    return ans


SOLVERS = [cargo, halfword]
