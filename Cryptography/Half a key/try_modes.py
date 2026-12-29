"""Nonce-prefixed ciphers and hash chains keyed from the private values (pure Python)."""
import hashlib, hmac, runpy, struct
g = runpy.run_path("try_keys.py")
ct, seeds, L = g["ct"], g["seeds"], g["L"]
P = b"BYPASS_CTF{"

def xt(a): return ((a << 1) ^ (0x1b if a & 0x80 else 0)) & 0xff
def mk_sbox():
    s, p, q = [0] * 256, 1, 1
    rot = lambda x, n: ((x << n) | (x >> (8 - n))) & 0xff
    while True:
        p = p ^ xt(p)
        q ^= (q << 1) & 0xff; q ^= (q << 2) & 0xff; q ^= (q << 4) & 0xff
        if q & 0x80: q ^= 0x09
        s[p] = q ^ rot(q, 1) ^ rot(q, 2) ^ rot(q, 3) ^ rot(q, 4) ^ 0x63
        if p == 1: break
    s[0] = 0x63
    return s
S = mk_sbox()

def expand(key):
    nk = len(key) // 4; w = [list(key[4*i:4*i+4]) for i in range(nk)]; rc = 1
    for i in range(nk, 4 * (nk + 7)):
        t = w[-1][:]
        if i % nk == 0:
            t = [S[x] for x in t[1:] + t[:1]]; t[0] ^= rc; rc = xt(rc)
        elif nk > 6 and i % nk == 4:
            t = [S[x] for x in t]
        w.append([a ^ b for a, b in zip(w[i - nk], t)])
    return [sum(w[i:i+4], []) for i in range(0, len(w), 4)]

def enc(rk, block):
    s = [a ^ b for a, b in zip(block, rk[0])]
    for r in range(1, len(rk)):
        s = [S[x] for x in s]
        s = [s[(i + 4 * (i % 4)) % 16] for i in range(16)]
        if r < len(rk) - 1:
            n = []
            for c in range(0, 16, 4):
                a = s[c:c+4]; t = a[0] ^ a[1] ^ a[2] ^ a[3]
                n += [a[i] ^ t ^ xt(a[i] ^ a[(i + 1) % 4]) for i in range(4)]
            s = n
        s = [a ^ b for a, b in zip(s, rk[r])]
    return bytes(s)
assert enc(expand(bytes(range(16))), bytes.fromhex("00112233445566778899aabbccddeeff")).hex() == "69c4e0d86a7b0430d8cdb78070b4c55a"

def chacha(key, nonce, ctr):
    st = list(struct.unpack("<4I", b"expand 32-byte k")) + list(struct.unpack("<8I", key)) + [ctr] + list(struct.unpack("<3I", nonce))
    x = st[:]
    r = lambda v, n: ((v << n) | (v >> (32 - n))) & 0xffffffff
    for _ in range(10):
        for a, b, c, d in ((0,4,8,12),(1,5,9,13),(2,6,10,14),(3,7,11,15),(0,5,10,15),(1,6,11,12),(2,7,8,13),(3,4,9,14)):
            for n1, n2 in ((16, 12), (8, 7)):
                x[a] = (x[a] + x[b]) & 0xffffffff; x[d] = r(x[d] ^ x[a], n1)
                x[c] = (x[c] + x[d]) & 0xffffffff; x[b] = r(x[b] ^ x[c], n2)
    return struct.pack("<16I", *[(a + b) & 0xffffffff for a, b in zip(x, st)])

x = lambda a, b: bytes(i ^ j for i, j in zip(a, b))
def report(name, pt):
    if pt.startswith(P) or P[:6] in pt:
        print("MATCH", name, pt)

keys = {}
for n, s in seeds.items():
    for h in ("sha256", "sha1", "md5", "sha512"):
        dg = hashlib.new(h, s).digest()
        keys[f"{h}({n})[:16]"] = dg[:16]
        if len(dg) >= 32: keys[f"{h}({n})[:32]"] = dg[:32]
    keys[n + "[:16]"], keys[n + "[:32]"], keys[n + "[-16:]"], keys[n + "[-32:]"] = s[:16], s[:32], s[-16:], s[-32:]

for n, k in keys.items():
    if len(k) not in (16, 32): continue
    rk = expand(k)
    # ECB-style / CTR with no nonce
    for start in (0, 1):
        report(f"ctr0+{start} {n}", x(ct, b"".join(enc(rk, (start + i).to_bytes(16, "big")) for i in range(3))))
    for nl in (8, 12, 16):
        iv, body = ct[:nl], ct[nl:]
        ctrs = [0, 1, 2] if nl < 16 else [int.from_bytes(iv, "big")]
        for st in ctrs:
            def block(i):
                v = st + i
                return iv + v.to_bytes(16 - nl, "big") if nl < 16 else (v % (1 << 128)).to_bytes(16, "big")
            report(f"ctr nonce{nl} start{st} {n}", x(body, b"".join(enc(rk, block(i)) for i in range(3))))
        if nl == 12:   # GCM with the tag placed before the body
            report(f"gcm nonce|tag|ct {n}", x(ct[28:], enc(rk, iv + (2).to_bytes(4, "big")) + enc(rk, iv + (3).to_bytes(4, "big"))))
        if nl == 16:
            o, ofb, cfb, prev = iv, b"", b"", iv
            for i in range(3):
                o = enc(rk, o); ofb += o
                seg = body[16*i:16*i+16]
                cfb += x(seg, enc(rk, prev)); prev = seg.ljust(16, b"\0")
            report(f"ofb {n}", x(body, ofb)); report(f"cfb {n}", cfb)
    if len(k) == 32:
        for st in (0, 1):
            report(f"chacha zero {st} {n}", x(ct, chacha(k, bytes(12), st)))
            report(f"chacha nonce12 {st} {n}", x(ct[12:], chacha(k, ct[:12], st)))

for n, s in seeds.items():
    for h in ("sha256", "sha512"):
        H = lambda b: hashlib.new(h, b).digest()
        k = H(s)
        streams = {}
        c, o = k, b""
        for _ in range(3): o += c; c = H(c)
        streams["chain"] = o
        streams["hmac-ctr"] = b"".join(hmac.new(k, i.to_bytes(4, "big"), h).digest() for i in range(3))
        streams["key+ctr"] = b"".join(H(k + i.to_bytes(4, "big")) for i in range(3))
        streams["ctr-dec"] = b"".join(H(s + str(i).encode()) for i in range(3))
        streams["ctr+seed"] = b"".join(H(i.to_bytes(4, "big") + s) for i in range(3))
        for m, st in streams.items():
            report(f"{h} {m} {n}", x(ct, st))
        for nl in (8, 12, 16):
            report(f"{h} nonce{nl} {n}", x(ct[nl:], b"".join(H(k + ct[:nl] + i.to_bytes(4, "big")) for i in range(3))))
for n, v in g["vals"].items():
    b = L(v); i = b.find(g["ks"])
    if i >= 0: report(f"raw {n} offset {i}", x(ct, b[i:]))
m = L(pow(int.from_bytes(ct, "big"), g["d"], g["N"]))
report("rsa", m)
print("done,", len(keys), "keys")
