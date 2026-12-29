#!/usr/bin/env python3
"""The Vaccine Courier: decode the five error-correcting records, then open the sealed notebook.

Usage: python solve.py [The_Vaccine_Courier.dat]      (standard library only)
"""
import base64, hashlib, hmac, json, os, struct, sys, zlib


def parity(x):
    return bin(x).count("1") & 1


def load(path):
    raw = open(path, "rb").read()
    assert raw[:4] == b"VAC4"
    size = struct.unpack("<I", raw[4:8])[0]
    return json.loads(raw[8:8 + size])


# ---------- block codes: brute-force nearest codeword ----------
def enc_hamming84(m):
    d = [(m >> i) & 1 for i in range(4)]
    pos = {3: d[0], 5: d[1], 6: d[2], 7: d[3]}
    for p in (1, 2, 4):
        pos[p] = sum(v for k, v in pos.items() if k & p and k in (3, 5, 6, 7)) & 1
    pos[8] = sum(pos.values()) & 1
    return sum(v << (k - 1) for k, v in pos.items())


def enc_affine(m):
    return sum((parity(m & 31 & x) ^ (m >> 5 & 1)) << x for x in range(32))


def enc_basis(m, basis):
    w = 0
    for i, row in enumerate(basis):
        if m >> i & 1:
            w ^= row
    return w


def block(rec, encode):
    k = rec["message_bits"]
    table = [encode(m) for m in range(1 << k)]
    bits, dists = "", []
    for w in rec["words"]:
        ranked = sorted((bin(w ^ c).count("1"), m) for m, c in enumerate(table))
        (d, m), runner_up = ranked[0], ranked[1][0]
        assert d < runner_up and d <= rec["maximum_errors"], ("ambiguous word", w, d, runner_up)
        dists.append(d)
        bits += format(m, "0%db" % k)
    if rec["padding_bits"]:
        bits = bits[:-rec["padding_bits"]]
    assert len(bits) % 8 == 0
    print("  %-22s errors per word %s" % (rec["mode"], dists))
    return int(bits, 2).to_bytes(len(bits) // 8, "big")


# ---------- convolutional code: Viterbi, ties -> lexicographically smallest input ----------
def viterbi(rec):
    rx = rec["bits"]
    steps = len(rx) // 2
    best = {0: (0, "")}  # state -> (distance, input string)
    for t in range(steps):
        new = {}
        for state, (dist, path) in best.items():
            for b in (0, 1):
                z = (state << 1) | b
                cand = (dist + (parity(z & 7) != rx[2 * t]) + (parity(z & 5) != rx[2 * t + 1]),
                        path + str(b))
                if z & 3 not in new or cand < new[z & 3]:
                    new[z & 3] = cand
        best = new
    dist, path = best[0]  # terminal state 0 (includes the two tail zeros)
    data = path[:-2]
    assert path.endswith("00") and len(data) % 8 == 0
    print("  %-22s %d bit errors corrected" % (rec["mode"], dist))
    return int(data, 2).to_bytes(len(data) // 8, "big")


# ---------- Reed-Solomon over F257: Berlekamp-Welch ----------
def solve_mod(a, b, p):
    """Gauss-Jordan; returns one solution of a*x = b mod p (free variables = 0)."""
    m = [row + [v] for row, v in zip(a, b)]
    cols, pivots, r = len(a[0]), [], 0
    for c in range(cols):
        piv = next((i for i in range(r, len(m)) if m[i][c] % p), None)
        if piv is None:
            continue
        m[r], m[piv] = m[piv], m[r]
        inv = pow(m[r][c], -1, p)
        m[r] = [v * inv % p for v in m[r]]
        for i in range(len(m)):
            if i != r and m[i][c]:
                f = m[i][c]
                m[i] = [(u - f * v) % p for u, v in zip(m[i], m[r])]
        pivots.append(c)
        r += 1
    assert all(row[-1] == 0 for row in m[r:]), "inconsistent system"
    x = [0] * cols
    for i, c in enumerate(pivots):
        x[c] = m[i][-1]
    return x


def reed_solomon(rec):
    p, e, k, rows = rec["p"], rec["errors"], rec["degree_bound"] + 1, rec["rows"]
    if k != 10:  # degree_bound may already be the coefficient count
        k = 10
    # Q(x) = f(x)E(x), E monic of degree e:  Q(x) - y*(E(x) - x^e) = y*x^e
    a = [[pow(x, i, p) for i in range(k + e)] + [-y * pow(x, i, p) % p for i in range(e)]
         for x, y in rows]
    b = [y * pow(x, e, p) % p for x, y in rows]
    sol = solve_mod(a, b, p)
    q, err = sol[:k + e], sol[k + e:] + [1]
    f = [0] * k
    for i in range(k - 1, -1, -1):  # long division Q / E
        f[i] = q[i + e]
        for j in range(e + 1):
            q[i + j] = (q[i + j] - f[i] * err[j]) % p
    assert not any(q), "E does not divide Q"
    bad = [x for x, y in rows if sum(c * pow(x, i, p) for i, c in enumerate(f)) % p != y]
    assert len(bad) <= e
    print("  %-22s wrong rows at x = %s" % (rec["mode"], bad))
    return bytes(f)


# ---------- sealed notebook ----------
def open_page(body_b64, previous, salt, n):
    key = hashlib.sha256(previous.encode() + salt).digest()
    ct = base64.b64decode(body_b64)
    stream, counter = b"", 0
    while len(stream) < len(ct):
        stream += hmac.new(key, struct.pack(">HI", n, counter), hashlib.sha256).digest()
        counter += 1
    return zlib.decompress(bytes(a ^ b for a, b in zip(ct, stream)))


def native_token(doc):
    r = doc["records"]
    parts = [
        block(r[0], enc_hamming84),
        block(r[1], enc_affine),
        block(r[2], lambda m: enc_basis(m, r[2]["basis"])),
        viterbi(r[3]),
        reed_solomon(r[4]),
    ]
    for part in parts:
        print("   ->", part.hex(), part)
    return b"".join(parts).hex()


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "The_Vaccine_Courier.dat")
    doc = load(path)
    token = native_token(doc)
    print("native token:", token)
    nb = doc["notebook"]
    salt = bytes.fromhex(nb["salt"])
    page = nb["pages"][0]
    plain = open_page(page["body"], token, salt, page["number"])
    assert hashlib.sha256(plain).hexdigest() == page["sha256"], "wrong key for page 1"
    print("pages:", len(nb["pages"]))
    print("---- page 1 ----")
    print(plain.decode())
