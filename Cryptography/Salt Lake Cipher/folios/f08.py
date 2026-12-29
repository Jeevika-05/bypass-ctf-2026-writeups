import itertools, random, zlib
from common import *
import gf2

f = load(8)

# ---- Unglossed Register: constraint propagation over lexeme splits ----
c = f["Unglossed Register"]
lex = obs(c, "compound-lexicon.json")
syms = lex["symbols"]
lo, hi = lex["minimum_lexeme_length"], lex["maximum_lexeme_length"]


def splits(s):
    for a in range(lo, hi + 1):
        for b in range(lo, hi + 1):
            d = len(s) - a - b
            if lo <= d <= hi:
                yield s[:a], s[a:a + b], s[a + b:]


ex = [(e["gloss"], list(splits(e["encoded"]))) for e in lex["examples"]]


def compatible(assign):
    words = list(assign.values())
    return not any(u.startswith(v) for u, v in itertools.permutations(words, 2))


def propagate(dom, ex):
    ex = list(ex)
    changed = True
    while changed:
        changed = False
        for n, (g, opts) in enumerate(ex):
            fixed = {s: next(iter(d)) for s, d in dom.items() if d is not None and len(d) == 1}
            keep = []
            for o in opts:
                m = {}
                ok = all(m.setdefault(s, w) == w and (dom[s] is None or w in dom[s]) for s, w in zip(g, o))
                ok = ok and compatible({**{k: v for k, v in fixed.items() if k not in m}, **m})
                if ok:
                    keep.append(o)
            if not keep:
                return None
            if len(keep) != len(opts):
                ex[n], changed = (g, keep), True
            for i, s in enumerate(g):
                seen = {o[i] for o in keep}
                new = seen if dom[s] is None else dom[s] & seen
                if not new:
                    return None
                if new != dom[s]:
                    dom[s], changed = new, True
    return dom, ex


def search(dom, ex):
    r = propagate(dom, ex)
    if r is None:
        return None
    dom, ex = r
    open_ = [s for s in syms if dom[s] is None or len(dom[s]) > 1]
    if not open_:
        return {s: next(iter(dom[s])) for s in syms}
    s = min(open_, key=lambda s: len(dom[s]) if dom[s] else 10 ** 9)
    for w in sorted(dom[s]):
        got = search({**dom, s: {w}}, ex)
        if got:
            return got


words = search({s: None for s in syms}, ex)
rev = {w: s for s, w in words.items()}
li = obs(c, "long-inscription.json")
enc, msg = li["encoded"], ""
while enc:
    w = next(w for w in rev if enc.startswith(w))
    msg, enc = msg + rev[w], enc[len(w):]
print("count", len(msg) == li["symbol_count"], "crc", zlib.crc32(msg.encode()) == li["crc32"])
check(c, "%s|%s" % (msg, ",".join(words[s] for s in syms)))

# ---- Parity-Coupled Permutation ----
c = f["Parity-Coupled Permutation"]
o = obs(c, "observations.json")
probes, N = o["probes"], len(o["probes"])
col = lambda vals, i: sum((v >> i & 1) << k for k, v in enumerate(vals))
X = [col([x for x, _ in probes], j) for j in range(32)]
Y = [col([y for _, y in probes], i) for i in range(32)]
# y_i ^ y_0 == x_pi(i) ^ x_pi(0) ^ const, up to the few false bits
dist = lambda a, b: min(bin(a ^ b).count("1"), N - bin(a ^ b).count("1"))
for p0 in range(32):
    perm = [p0]
    for i in range(1, 32):
        d, j = min((dist(Y[i] ^ Y[0], X[j] ^ X[p0]), j) for j in range(32) if j != p0)
        if d > 17:
            break
        perm.append(j)
    if len(perm) == 32 and len(set(perm)) == 32:
        break
ones = (1 << N) - 1
base = Y[0] ^ X[perm[0]]
const = [0]
for i in range(1, 32):
    const.append(int(bin(Y[i] ^ X[perm[i]] ^ base).count("1") > N / 2))
Z = [Y[i] ^ X[perm[i]] ^ (ones if const[i] else 0) for i in range(32)]       # parity(m,x) ^ c0
z = [int(sum(Z[i] >> k & 1 for i in range(32)) > 16) for k in range(N)]
v = gf2.solve([(x | 1 << 32, z[k]) for k, (x, _) in enumerate(probes)], 33)
m, c0 = v & 0xffffffff, v >> 32
const = [b ^ c0 for b in const]
print("false bits", sum(bin(Z[i] ^ col(z, 0) if False else Z[i] ^ sum(b << k for k, b in enumerate(z))).count("1") for i in range(32)))
# invert: y_i = x_pi(i) ^ parity(m & x) ^ const_i, for either parity value keep the consistent one
out = b""
for y in o["target"]:
    sols = []
    for s in (0, 1):
        x = 0
        for i in range(32):
            x |= ((y >> i & 1) ^ const[i] ^ s) << perm[i]
        if bin(x & m).count("1") & 1 == s:
            sols.append(x)
    assert len(sols) == 1, sols
    out += sols[0].to_bytes(4, "little")
check(c, out.rstrip(b"\0").decode())
