"""Batch 1: reversible cellular loom and parity-card image recovery."""
import itertools, zlib


def rotl(x, k, w):
    k %= w
    return ((x << k) | (x >> (w - k))) & ((1 << w) - 1)


def loom(case):
    j = case["observations"][0]["json"]
    w = j["width"]
    M = (1 << w) - 1
    found = []
    for flip in (0, 1):          # which integer direction counts as "left neighbour"
        def F(rule, B):
            L = rotl(B, 1, w) if not flip else rotl(B, w - 1, w)
            R = rotl(B, w - 1, w) if not flip else rotl(B, 1, w)
            out = 0
            for idx in range(8):
                if rule >> idx & 1:
                    out |= (L if idx & 4 else ~L) & (B if idx & 2 else ~B) & (R if idx & 1 else ~R)
            return out & M
        for rule in range(256):
            sims = []
            for c in j["calibration"]:
                A, B = c["initial"]
                for _ in range(c["steps"]):
                    A, B = B, A ^ F(rule, B)
                sims.append((A, B, c["exported"]))
            for k in range(w):
                for sign in (1, -1):
                    if all(rotl(A, sign * k, w) == e[0] and rotl(B, sign * k, w) == e[1] for A, B, e in sims):
                        found.append((flip, rule, sign, k))
    assert found, "no model"
    flip, rule, sign, k = found[0]
    if len(found) > 1:
        print("  loom: %d candidate models:" % len(found), found)
    def F(B, rule=rule):
        L = rotl(B, 1, w) if not flip else rotl(B, w - 1, w)
        R = rotl(B, w - 1, w) if not flip else rotl(B, 1, w)
        out = 0
        for idx in range(8):
            if rule >> idx & 1:
                out |= (L if idx & 4 else ~L) & (B if idx & 2 else ~B) & (R if idx & 1 else ~R)
        return out & M
    A, B = (rotl(x, -sign * k, w) for x in j["exported_terminal"])
    for _ in range(j["main_steps"]):
        # forward: (A,B) -> (B, A^F(B)); rewind: previous B = A_now, previous A = B_now ^ F(A_now)
        A, B = B ^ F(A), A
    return "%d,%d,%d,%d" % (rule, k % w if sign == 1 else (-k) % w, A, B) if False else \
        "%d,%d,%d,%d" % (rule, k, A, B)


def parities(case):
    j = case["observations"][0]["json"]
    n = j["width"] ** 2
    known = {int(k): v for k, v in j["known"].items()}
    unknown = [i for i in range(n) if i not in known]
    col = {c: t for t, c in enumerate(unknown)}
    nv = len(unknown)
    piv = {}
    for p in j["parities"]:
        r, b = 0, p["parity"]
        for c in p["cells"]:
            if c in known:
                b ^= known[c]
            else:
                r |= 1 << col[c]
        r |= b << nv
        for c, pr in piv.items():
            if r >> c & 1:
                r ^= pr
        low = r & ((1 << nv) - 1)
        if not low:
            assert not r >> nv, "inconsistent"
            continue
        c = low.bit_length() - 1
        for k in piv:
            if piv[k] >> c & 1:
                piv[k] ^= r
        piv[c] = r
    assert len(piv) == nv, "rank %d of %d" % (len(piv), nv)
    img = dict(known)
    for c, t in enumerate(unknown):
        img[t] = piv[c] >> nv & 1
    s = "".join(str(img[i]) for i in range(n))
    assert zlib.crc32(s.encode()) == j["checksum"], "crc mismatch"
    return s


SOLVERS = [loom, parities]
