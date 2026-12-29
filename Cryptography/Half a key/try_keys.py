"""Find the keystream: test hash derivations of the private values against the known flag prefix."""
import hashlib, itertools, json, runpy
g = runpy.run_path("solve.py")
p, q, d, N = g["p"], g["q"], g["dk"], g["N"]
ct = bytes.fromhex(g["d"]["flag_ciphertext"])
known = b"BYPASS_CTF{"
ks = bytes(x ^ y for x, y in zip(ct, known))
print("keystream prefix:", ks.hex())

L = lambda x: x.to_bytes((x.bit_length() + 7) // 8, "big")
vals = {"p": p, "q": q, "d": d, "phi": (p - 1) * (q - 1), "minpq": min(p, q), "maxpq": max(p, q), "p+q": p + q}
seeds = {}
for n, v in vals.items():
    seeds[n + ":bytes"] = L(v)
    seeds[n + ":le"] = L(v)[::-1]
    seeds[n + ":dec"] = str(v).encode()
    seeds[n + ":hex"] = format(v, "x").encode()
for x, y in itertools.permutations(["p", "q"]):
    seeds[x + "||" + y] = L(vals[x]) + L(vals[y])
    seeds[x + "||" + y + ":dec"] = (str(vals[x]) + str(vals[y])).encode()

def streams(s):
    for h in ("sha256", "sha1", "sha512", "md5", "sha3_256", "sha384"):
        H = lambda b: hashlib.new(h, b).digest()
        yield h + " repeat", H(s) * 8
        for name, w, start in (("ctr4", 4, 0), ("ctr8", 8, 0), ("ctr4+1", 4, 1)):
            yield h + " " + name, b"".join(H(s + i.to_bytes(w, "big")) for i in range(start, start + 8))
    yield "shake256", hashlib.shake_256(s).digest(64)
    yield "raw", s
    yield "raw tail", s[-len(ct):]

for n, s in seeds.items():
    for m, st in streams(s):
        if st[:11] == ks:
            print("MATCH", n, m, bytes(x ^ y for x, y in zip(ct, st)))
