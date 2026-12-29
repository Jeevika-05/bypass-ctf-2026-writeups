"""Pohlig-Hellman on the smooth group order, then decrypt the static.
Needs Python 3.8+ and openssl on PATH."""
import hashlib, json, math, pathlib, subprocess, time

here = pathlib.Path(__file__).parent
d = json.loads((here / "beacon.json").read_text())
p, g, A = d["p"], d["g"], d["A"]
ct = bytes.fromhex(d["flag_ciphertext"])

# prime factors of p-1, as found by factor.py
FACTORS = [2, 904898101, 2455863073, 3786465197, 3914599631, 4609161301, 5689296659,
           7174665863, 8354868023, 8579525827, 8712499427, 10288003463, 12819100267,
           14484115433, 15109127641, 15815676271, 17070904247]
assert math.prod(FACTORS) == p - 1


def bsgs(base, target, order):
    m = math.isqrt(order) + 1
    table, cur = {}, 1
    for j in range(m):
        table.setdefault(cur, j)
        cur = cur * base % p
    step = pow(base, -m, p)
    cur = target
    for i in range(m):
        if cur in table:
            return i * m + table[cur]
        cur = cur * step % p
    raise ValueError("no log")


# order of g
order = p - 1
for q in FACTORS:
    if pow(g, order // q, p) == 1:
        order //= q
print("order of g is p-1" if order == p - 1 else f"order of g is (p-1)/{(p-1)//order}")

x, mod = 0, 1
for q in FACTORS:
    if order % q:
        continue
    t = time.time()
    r = bsgs(pow(g, order // q, p), pow(A, order // q, p), q)
    x += mod * ((r - x) * pow(mod, -1, q) % q)
    mod *= q
    print(f"q={q}: x mod q = {r} ({time.time()-t:.1f}s)", flush=True)

assert pow(g, x, p) == A
print("x =", x)

# decrypt: AES-128-CTR, key = SHA-256(x as big-endian bytes)[:16], IV = 0
key = hashlib.sha256(x.to_bytes((x.bit_length() + 7) // 8, "big")).digest()[:16]
pt = subprocess.run(["openssl", "enc", "-d", "-aes-128-ctr", "-K", key.hex(), "-iv", "00" * 16],
                    input=ct, capture_output=True, check=True).stdout
print(pt.decode())
