"""Batch 10: packed 4-byte instruction VM (field order + masks by vote) and sheared Hamming(7,4) codebook."""
import collections, hashlib, itertools, zlib


def rol8(x, k):
    k %= 8
    return ((x << k) | (x >> (8 - k))) & 255


OPS = ["XOR3", "ADDSUB", "ROT", "SWAP"]


def step(name, r, a, b, c, back=False):
    if name == "XOR3":
        r[a] ^= r[b] ^ r[c]
    elif name == "ADDSUB":
        r[a] = (r[a] + (-1 if back else 1) * (r[b] - r[c])) & 255
    elif name == "ROT":
        k = r[b] & 7
        r[a] = rol8(r[a], -k if back else k)
    elif name == "SWAP":
        r[a], r[b] = r[b], r[a]


def bus(case):
    j = case["observations"][0]["json"]
    # field order (physical byte i carries logical field order[i]) and masks, by vote
    order, masks = [], []
    for i in range(4):
        best = None
        for f in range(4):
            c = collections.Counter(phys[i] ^ log[f] for log, phys in j["assembly"])
            (m, n), = c.most_common(1)
            if best is None or n > best[0]:
                best = (n, f, m)
        order.append(best[1]); masks.append(best[2])
    assert sorted(order) == [0, 1, 2, 3], order
    bad = sum(any(phys[i] ^ masks[i] != log[order[i]] for i in range(4)) for log, phys in j["assembly"])
    print("  assembly rows disagreeing with the model:", bad)

    def unpack(phys):
        out = [0] * 4
        for i in range(4):
            out[order[i]] = phys[i] ^ masks[i]
        return out
    traces = [(t[0], [unpack(p) for p in t[1]], t[2]) for t in j["traces"]]
    codes = sorted({i[0] for _, ins, _ in traces for i in ins} | {unpack(p)[0] for p in j["program"]})
    assert len(codes) == 4, codes
    found = []
    for perm in itertools.permutations(OPS):
        op = dict(zip(codes, perm))
        ok = True
        for before, ins, after in traces:
            r = list(before)
            for c, a, b, d in ins:
                step(op[c], r, a, b, d)
            if r != after:
                ok = False
                break
        if ok:
            found.append(op)
    assert len(found) == 1, len(found)
    op = found[0]
    r = list(j["terminal"])
    for p in reversed(j["program"]):
        c, a, b, d = unpack(p)
        step(op[c], r, a, b, d, back=True)
    ans = bytes(r).hex()
    assert hashlib.sha256(ans.encode()).hexdigest() == j["answer_sha256"], "sha mismatch"
    return ans


def encode(nib):
    d = [(nib >> s) & 1 for s in (3, 2, 1, 0)]
    w = [0] * 8
    w[3], w[5], w[6], w[7] = d
    w[1] = w[3] ^ w[5] ^ w[7]
    w[2] = w[3] ^ w[6] ^ w[7]
    w[4] = w[5] ^ w[6] ^ w[7]
    return w[1:]


def codebook(case):
    cap, cal = (o["json"] for o in case["observations"])
    train = cal["training"]
    sols = []
    for perm in itertools.permutations(range(7)):         # observed bit k carries canonical bit perm[k]
        ds = [[o[k] ^ encode(n)[perm[k]] for k in range(7)] for n, o in train]
        pol = [int(sum(d[k] for d in ds) * 2 > len(ds)) for k in range(7)]
        if all(sum(a != b for a, b in zip(d, pol)) <= 1 for d in ds):
            sols.append((perm, pol))
    assert len(sols) == 1, len(sols)
    perm, pol = sols[0]
    nw = cap["word_count"]
    tag_plane = {t["tag"]: t["actual_plane"] for t in cal["plane_tags"]}
    planes = {}
    for i, tag in enumerate(cap["planes"]):
        planes[tag_plane[tag]] = cap["bits"][i * nw:(i + 1) * nw]
    nibs = []
    for w in range(nw):
        obs = [int(planes[k][w]) for k in range(7)]
        cw = [0] * 7
        for k in range(7):
            cw[perm[k]] = obs[k] ^ pol[k]
        s1 = cw[0] ^ cw[2] ^ cw[4] ^ cw[6]
        s2 = cw[1] ^ cw[2] ^ cw[5] ^ cw[6]
        s3 = cw[3] ^ cw[4] ^ cw[5] ^ cw[6]
        e = s1 + 2 * s2 + 4 * s3
        if e:
            cw[e - 1] ^= 1
        nibs.append(cw[2] * 8 + cw[4] * 4 + cw[5] * 2 + cw[6])
    for hi_first in (True, False):
        raw = bytes((nibs[i] << 4 | nibs[i + 1]) if hi_first else (nibs[i + 1] << 4 | nibs[i]) for i in range(0, nw, 2))
        if zlib.crc32(raw[:-4]) == int.from_bytes(raw[-4:], "big"):
            return "%s|%s|%s" % (raw[:-4].decode("ascii"), ",".join(map(str, perm)), "".join(map(str, pol)))
    raise ValueError("crc mismatch")


SOLVERS = [bus, codebook]
