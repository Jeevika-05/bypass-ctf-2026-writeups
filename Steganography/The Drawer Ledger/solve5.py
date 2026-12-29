"""Stage 3: majority vote over the three views, Reed decoding of RM(4,10), decrypt.
Run from this folder:  python solve5.py   (needs work/stage3.json from solve4.py)
"""
import hashlib, hmac, json, struct
from pathlib import Path

meta = json.loads((Path(__file__).resolve().parent / "work" / "stage3.json").read_bytes())
compact = lambda o: json.dumps(o, separators=(",", ":")).encode()

votes = [0] * 1024
for view in meta["views"]:
    raw = bytes.fromhex(view["data"])
    for j in range(1024):
        bit = raw[j // 8] >> (7 - j % 8) & 1          # MSB first
        votes[(view["a"] * j + view["b"]) % 1024] += bit
table = [int(v >= 2) for v in votes]

pop = lambda m: bin(m).count("1")
coef = {}
rest = table[:]
for deg in range(4, -1, -1):                            # Reed majority-logic decoding
    layer = [m for m in range(1024) if pop(m) == deg]
    for m in layer:
        subs = [s for s in range(1024) if s & m == s]
        frees = [u for u in range(1024) if u & m == 0]
        ones = sum(sum(rest[u | s] for s in subs) & 1 for u in frees)
        coef[m] = int(2 * ones > len(frees))
    for x in range(1024):
        rest[x] ^= sum(coef[m] for m in layer if x & m == m) & 1
print("distance from majority table:", sum(rest), "(expected 28)")

material = compact([[m, coef[m]] for m in sorted(coef)])
key = hashlib.sha256(material).digest()
ct = bytes.fromhex(meta["sealed"]["ciphertext"])
stream = b"".join(hmac.new(key, struct.pack(">I", i), hashlib.sha256).digest()
                  for i in range(len(ct) // 32 + 1))
pt = bytes(a ^ b for a, b in zip(ct, stream))
print("plaintext sha256 ok:", hashlib.sha256(pt).hexdigest() == meta["sealed"]["sha256"])
print(pt.decode("utf-8", "replace"))
