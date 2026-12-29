#!/usr/bin/env python3
"""The Brick Tax: PNG -> two hidden layers -> 100 stones -> wall -> domino DP -> decrypt.
The affine map was found with brute.py (see NOTES.md)."""
import hashlib, hmac, json, os, random, zlib
import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
N = 353

# 1. two 2-bit layers: (R-G) and (B-G), one value per 6x6 block
a = np.array(Image.open(os.path.join(here, "The_Brick_Tax.png"))).astype(int)
cells = a[3::6, 3::6]
vr = (-(cells[..., 0] - cells[..., 1]) // 2) % 4
vb = (-(cells[..., 2] - cells[..., 1]) // 2) % 4

# 2. align with the affine map mod 353 fixed by the registration marks, then XOR
X, Y = np.meshgrid(np.arange(N), np.arange(N))
out = vr ^ vb[(266 * X + 303 * Y + 253) % N, (238 * X + 19 * Y + 62) % N]
os.makedirs(os.path.join(here, "screenshots"), exist_ok=True)
Image.fromarray((out * 85).astype(np.uint8)).resize((N * 3, N * 3), Image.NEAREST).save(
    os.path.join(here, "screenshots", "wall_survey.png"))

# 3. undo each stone's ink permutation and dihedral transform
CORNERS = [(1, 1), (1, 22), (22, 22), (22, 1)]   # clockwise from TL: inks 3,2,1,0

def edges(s):                                    # N, W, S, E dot strips
    return [s[0, 4:19], s[4:19, 0], s[23, 4:19], s[4:19, 23]]

def badness(s):                                  # dots outside 4..18, then stray inks
    full = [s[0], s[:, 0], s[23], s[:, 23]]
    outside = sum(int((f != 0).sum() - (f[4:19] != 0).sum()) for f in full)
    return outside, sum(int((e == 3).sum()) for e in edges(s))

def orient(t):
    ring = np.concatenate([t[1:4, 4:20].ravel(), t[20:23, 4:20].ravel(),
                           t[4:20, 1:4].ravel(), t[4:20, 20:23].ravel()])
    background = np.bincount(ring, minlength=4).argmax()
    found = []
    for s in (np.rot90(m, k) for m in (t, t.T) for k in range(4)):
        c = [int(s[p]) for p in CORNERS]
        if len(set(c)) == 4 and c[3] == background:
            perm = np.zeros(4, int)
            for k, v in enumerate(c):
                perm[v] = 3 - k
            found.append(perm[s])
    return min(found, key=badness)

stones = [orient(out[72 + 24 * i:96 + 24 * i, 56 + 24 * j:80 + 24 * j])
          for i in range(10) for j in range(10)]

# 4. seam dots: Hamming(15,11), even-weight words, codebook from the survey text
BOOK = [0, 3, 5, 6, 8, 11, 13, 14, 17]
DATA_POS = [p for p in range(1, 16) if p & (p - 1)]

def encode(d):
    word = syndrome = 0
    for i, p in enumerate(DATA_POS):
        if d >> i & 1:
            word |= 1 << (p - 1)
            syndrome ^= p
    for k in range(4):
        if syndrome >> k & 1:
            word |= 1 << ((1 << k) - 1)
    return word

WORDS = [encode(d) for d in BOOK]

def seam_candidates(e):
    w = sum((int(v) & 1) << i for i, v in enumerate(e))
    dist = [bin(w ^ c).count("1") for c in WORDS]
    return {i for i, d in enumerate(dist) if d == min(dist) and d <= 2}

SEAMS = [[seam_candidates(e) for e in edges(s)] for s in stones]

# 5. core 16x16: serial, four costs, 54 receipt bytes
def core(s):
    q = s[4:20, 4:20].ravel()
    return bytes(int(q[i]) << 6 | int(q[i + 1]) << 4 | int(q[i + 2]) << 2 | int(q[i + 3])
                 for i in range(0, 256, 4))

D = [core(s) for s in stones]
serial = [int.from_bytes(d[:2], "big") for d in D]
cost = [[int.from_bytes(d[2 + 2 * k:4 + 2 * k], "big") for k in range(4)] for d in D]

# 6. edge-matching: outside seams are 0, touching seams are equal
def walls():
    grid, used = [None] * 100, set()

    def dfs(pos, south, east):
        if pos == 100:
            yield grid[:]
            return
        r, c = divmod(pos, 10)
        need_n = {0} if r == 0 else south[c]
        need_w = {0} if c == 0 else east
        for k in range(100):
            if k in used:
                continue
            n, w, s, e = SEAMS[k]
            if not (n & need_n and w & need_w):
                continue
            if (0 not in s if r == 9 else not s - {0}) or (0 not in e if c == 9 else not e - {0}):
                continue
            below = south[:]
            below[c] = s - {0}
            grid[pos] = k
            used.add(k)
            yield from dfs(pos + 1, below, e - {0})
            used.discard(k)

    yield from dfs(0, [None] * 10, None)

for wall in walls():
    blob = b"".join(D[k][10:] for k in wall)
    try:
        receipt = json.loads(blob[2:2 + int.from_bytes(blob[:2], "big")])
    except ValueError:
        continue
    order = json.dumps([serial[k] for k in wall], separators=(",", ":")).encode()
    if hashlib.sha256(order).hexdigest() == receipt["wall_sha256"]:
        break
else:
    raise SystemExit("no wall matches wall_sha256")
print("wall verified")

# 7. minimum-cost domino tiling (broken-profile DP over mask, verticals, mod 11, mod 7)
def domino(r, c, down):
    p = r * 10 + c
    x, y = wall[p], wall[p + (10 if down else 1)]
    (side_x, side_y) = (2, 0) if down else (3, 1)
    common = SEAMS[x][side_x] & SEAMS[y][side_y]
    assert len(common) == 1, "ambiguous seam"
    sid = common.pop()
    price = cost[x][side_x] + cost[y][side_y]
    seam = (sid * (r + 1) + 3 * (c + 1) + (7 if down else 1)) % 11
    stamp = ((serial[x] ^ serial[y]) + sid * (c + 1) + 7 * r) % 7
    return price, seam, stamp, sid

INF = 10 ** 9
dp = np.full((1024, 25, 11, 7), INF, np.int64)
dp[0, 0, 0, 0] = 0
history = []
masks = np.arange(1024)
for p in range(100):
    r, c = divmod(p, 10)
    bit = 1 << c
    new = np.full_like(dp, INF)
    came = np.zeros(dp.shape, np.int8)          # 1 covered, 2 horizontal, 3 vertical

    def relax(src, dst, values, tag):
        better = values < new[dst]
        new[dst] = np.where(better, values, new[dst])
        came[dst] = np.where(better, tag, came[dst])

    covered = masks[masks & bit != 0]
    relax(covered, covered ^ bit, dp[covered], 1)
    empty = masks[masks & bit == 0]
    if c < 9:
        src = empty[empty & (bit << 1) == 0]
        price, seam, stamp, _ = domino(r, c, False)
        relax(src, src | (bit << 1), np.roll(dp[src] + price, (seam, stamp), (2, 3)), 2)
    if r < 9:
        price, seam, stamp, _ = domino(r, c, True)
        shifted = np.full((len(empty), 25, 11, 7), INF, np.int64)
        shifted[:, 1:] = np.roll(dp[empty] + price, (seam, stamp), (2, 3))[:, :-1]
        relax(empty, empty | bit, shifted, 3)
    dp = new
    history.append(came)

mask, v, s, t = 0, 24, 7, 3
print("minimum cost", int(dp[mask, v, s, t]), "expected", receipt["minimum_cost"])
assert dp[mask, v, s, t] == receipt["minimum_cost"]

material = []
for p in range(99, -1, -1):
    r, c = divmod(p, 10)
    bit = 1 << c
    tag = history[p][mask, v, s, t]
    if tag == 1:
        mask |= bit
        continue
    assert tag in (2, 3)
    down = tag == 3
    _, seam, stamp, sid = domino(r, c, down)
    mask ^= bit if down else bit << 1
    v, s, t = v - down, (s - seam) % 11, (t - stamp) % 7
    material.append([r, c, "D" if down else "R", serial[wall[p]],
                     serial[wall[p + (10 if down else 1)]], sid])
material.reverse()

# 8. the tiling is the key to the next payload
def unseal(material, sealed):
    key = hashlib.sha256(json.dumps(material, separators=(",", ":")).encode()).digest()
    ct = bytes.fromhex(sealed["ciphertext"])
    stream = b"".join(hmac.new(key, i.to_bytes(4, "big"), hashlib.sha256).digest()
                      for i in range(len(ct) // 32 + 1))
    pt = bytes(x ^ y for x, y in zip(ct, stream))
    return pt if hashlib.sha256(pt).hexdigest() == sealed["sha256"] else None

pt = unseal(material, receipt["sealed"])
assert pt, "wrong tiling"
load = json.loads(zlib.decompress(pt))

# 9. load test: 50 bits, exactly `ones` set, weighted index sum mod 17, least disagreement.
#    Annealing with swap moves; every candidate within the bound is checked against the seal.
n = len(material)
adj = [[] for _ in range(n)]
for i, j, p, w in load["observations"]:
    adj[i].append((j, p, w))
    adj[j].append((i, p, w))
rng = random.Random(1)
seen = set()

def gain(b, i):                       # change in penalty if bit i flips
    return sum(-w if b[i] ^ b[j] != p else w for j, p, w in adj[i])

def search():
    best = INF
    for restart in range(20000):
        on = set(rng.sample(range(n), load["ones"]))
        b = [int(i in on) for i in range(n)]
        total = sum(w for i, j, p, w in load["observations"] if b[i] ^ b[j] != p)
        weighted = sum((i + 1) * b[i] for i in range(n))
        temp = 12.0
        while temp > 0.3:
            i = rng.choice([k for k in range(n) if b[k]])
            j = rng.choice([k for k in range(n) if not b[k]])
            d = gain(b, i); b[i] = 0
            d += gain(b, j); b[j] = 1
            if d <= 0 or rng.random() < pow(2.718281828, -d / temp):
                total += d
                weighted += j - i
                if total <= load["upper_bound"] and weighted % 17 == load["residue"]:
                    if total < best:
                        best = total
                        print("penalty", total, "restart", restart, flush=True)
                    if tuple(b) not in seen:
                        seen.add(tuple(b))
                        found = unseal(b, load["sealed"])
                        if found:
                            return found
            else:
                b[i], b[j] = 1, 0
            temp *= 0.999
    raise SystemExit("not found")

print(search().decode(errors="replace"))
