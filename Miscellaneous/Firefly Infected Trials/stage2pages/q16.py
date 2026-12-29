"""Batch 16: affine letter operators over F65537 (consensus fit, invert program) and integer square-lift rewind."""
import collections, hashlib, itertools


def serial(case):
    j = case["observations"][0]["json"]
    p = j["p"]
    by = collections.defaultdict(list)
    for L, x, y in j["probes"]:
        by[L].append((x, y))
    ab = {}
    for L, pts in by.items():
        votes = collections.Counter()
        for (x1, y1), (x2, y2) in itertools.combinations(pts, 2):
            if (x1 - x2) % p:
                a = (y1 - y2) * pow(x1 - x2, -1, p) % p
                votes[(a, (y1 - a * x1) % p)] += 1
        (a, b), n = votes.most_common(1)[0]
        agree = sum((a * x + b) % p == y for x, y in pts)
        print("  %s: a=%d b=%d agree %d/%d" % (L, a, b, agree, len(pts)))
        ab[L] = (a, b)
    x = j["terminal"]
    for L in reversed(j["program"]):
        a, b = ab[L]
        x = (x - b) * pow(a, -1, p) % p
    ans = str(x)
    assert hashlib.sha256(ans.encode()).hexdigest() == j["answer_sha256"], "sha mismatch"
    return ans


def lifts(case):
    j = case["observations"][0]["json"]
    cells = [int(v) for v in j["terminal"]]
    for i, k, c in reversed(j["operations"]):
        assert i != k
        cells[i] -= c * cells[k] ** 2
    ans = ",".join(map(str, cells))
    assert hashlib.sha256(ans.encode()).hexdigest() == j["answer_sha256"], "sha mismatch"
    return ans


SOLVERS = [serial, lifts]
