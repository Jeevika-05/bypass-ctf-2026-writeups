"""Stage 2: recover the two polynomials of each stream and unpack them."""
import json
from solve import berlekamp_welch, peval, pmul, padd, sqrt_mod, trim

P = 65539
# (x->tag slope, offset), (y->export slope, offset), from probe.py
MAPS = [((45001, 41849), (37961, 6369)), ((44587, 60727), (21037, 41746))]
d = json.load(open("work/restored_archive.json", encoding="utf-8"))


def poly_sqrt(D):
    """Square root of an even-degree polynomial over F_P (either sign)."""
    D = trim(D)
    n = (len(D) - 1) // 2
    e = [0] * (n + 1)
    e[n] = sqrt_mod(D[-1], P)[0]
    for k in range(n - 1, -1, -1):
        acc = sum(e[i] * e[n + k - i] for i in range(k + 1, n))
        e[k] = (D[n + k] - acc) * pow(2 * e[n], -1, P) % P
    assert trim(pmul(e, e, P)) == D, "not a square"
    return e


FOUND = {}
for si, (s, ((ta, tb), (ya, yb))) in enumerate(zip(d["streams"], MAPS)):
    unt = lambda v: (v - tb) * pow(ta, -1, P) % P
    uny = lambda v: (v - yb) * pow(ya, -1, P) % P
    pts = [(unt(t), uny(u), uny(w)) for t, u, w in s["samples"]]
    polys = []
    for col, deg in ((1, 9), (2, 18)):
        for errs in range((len(pts) - deg - 1) // 2, -1, -1):
            F = berlekamp_welch([(r[0], r[col]) for r in pts], deg, errs, P)
            if F:
                bad = sum(peval(F, r[0], P) != r[col] for r in pts)
                print("stream", si, "degree", deg, "bad samples", bad)
                polys.append(F)
                break
    S, T = polys
    R = poly_sqrt(padd(pmul(S, S, P), [-4 * v for v in T], P))
    half = pow(2, -1, P)
    for name, sign in (("A", 1), ("B", -1)):
        Q = [(a + sign * b) * half % P for a, b in zip(S, R + [0] * 10)]
        print("stream", si, name, Q)
        FOUND[si, name] = Q
        if max(Q) < 65536:
            raw = b"".join(c.to_bytes(2, "big") for c in Q)
            print("   low-first ", raw)
            print("   high-first", b"".join(c.to_bytes(2, "big") for c in Q[::-1]))

# ---- reassemble the dispatch: u16be length, data, crc32be, padding ----
import zlib

raw = b"".join(c.to_bytes(2, "big") for key in ((0, "B"), (0, "A"), (1, "A"), (1, "B")) for c in FOUND[key])
n = int.from_bytes(raw[:2], "big")
DISPATCH = raw[2:2 + n]
crc = int.from_bytes(raw[2 + n:6 + n], "big")
print("dispatch", n, DISPATCH, "crc ok:", zlib.crc32(DISPATCH) == crc)
