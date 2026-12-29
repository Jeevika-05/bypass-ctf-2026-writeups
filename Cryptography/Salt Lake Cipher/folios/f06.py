import itertools, sys, zlib
from common import *
sys.path.insert(0, ROOT)
from solve import peval

f = load(6)

c = f["Broken Telegraph: Lost Codebook"]
o = obs(c, "telegraph.json")
tx = [int(b) for b in o["transmitted_bits"]]
n, L = len(tx), o["lanes"]
missing = sorted(k for k, v in o["partial_lengths"].items() if v is None)
bursts = [[(s, l) for l in o["burst_lengths"] for s in range(a, b - l + 1)] for a, b in o["burst_windows"]]


def decode(lengths, bits):
    code, prev, table = 0, 0, {}
    for ln, ch in sorted((v, k) for k, v in lengths.items()):
        code <<= ln - prev
        if code >> ln:
            return None
        table[ln, code] = ch
        code, prev = code + 1, ln
    out, v, ln = "", 0, 0
    for b in bits:
        v, ln = v * 2 + b, ln + 1
        if (ln, v) in table:
            out, v, ln = out + table[ln, v], 0, 0
        elif ln > prev:
            return None
    return out if ln == 0 else None


hits = []
for assign in itertools.permutations(o["erased_length_multiset"]):
    lengths = {**o["partial_lengths"], **dict(zip(missing, assign))}
    for b1 in bursts[0]:
        for b2 in bursts[1]:
            fixed = tx[:]
            for s, l in (b1, b2):
                for i in range(s, s + l):
                    fixed[i] ^= 1
            raw, pos = [0] * n, 0
            for lane in range(L):
                size = len(range(lane, n, L))
                raw[lane::L] = fixed[pos:pos + size]
                pos += size
            text = decode(lengths, raw)
            if text and len(text) == o["plaintext_length"] and zlib.crc32(text.encode()) == o["crc32"]:
                hits.append("%s|%d:%d,%d:%d|%s" % (text, *b1, *b2,
                            ",".join("%s:%d" % (k, lengths[k]) for k in missing)))
assert len(set(hits)) == 1, hits
check(c, hits[0])

c = f["Root Register"]
o = obs(c, "observations.json")
p, F = o["p"], o["coefficients"]
roots = [x for x in range(p) if peval(F, x, p) == 0]
assert len(roots) == 9
check(c, ",".join(map(str, roots)))
