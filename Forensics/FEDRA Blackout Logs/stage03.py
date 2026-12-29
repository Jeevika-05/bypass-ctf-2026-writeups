# Stage 3: axis-transform matching and noisy-copy reconstruction
import json, zlib
from collections import Counter

# record 0: Matching Vault
left = json.load(open("stage03/r0/left-register.json"))
right = json.load(open("stage03/r0/right-register.json"))
left, right = left["records"], right["records"]
transform = []
for i in range(5):
    best = None
    for p in range(5):
        for s in (1, -1):
            off, n = Counter(r["signature"][i] - s * l["signature"][p] for l in left for r in right).most_common(1)[0]
            if best is None or n > best[0]:
                best = (n, p, s, off)
    transform.append(best)
print("transform (votes, left axis, sign, offset):", transform)
assert sorted(t[1] for t in transform) == list(range(5))
pairs = []
for l in left:
    image = [s * l["signature"][p] + off for _, p, s, off in transform]
    hits = [r["id"] for r in right if sum(a == b for a, b in zip(image, r["signature"])) >= 4]
    assert len(hits) == 1, (l["id"], hits)
    pairs.append((l["id"], hits[0]))
ans0 = ",".join(f"{a}:{b}" for a, b in sorted(pairs))
print(ans0)

# record 1: Scarred Inscription
j = json.load(open("stage03/r1/inscriptions.json"))
A, N = j["alphabet"], j["original_length"]


def dist(a, b):
    # Myers bit-parallel Levenshtein distance
    peq = {}
    for i, c in enumerate(a):
        peq[c] = peq.get(c, 0) | 1 << i
    mask, high, score = (1 << len(a)) - 1, 1 << (len(a) - 1), len(a)
    pv, mv = mask, 0
    for c in b:
        eq = peq.get(c, 0)
        xv = eq | mv
        xh = (((eq & pv) + pv) ^ pv) | eq
        ph = mv | (~(xh | pv) & mask)
        mh = pv & xh
        score += bool(ph & high) - bool(mh & high)
        ph = ((ph << 1) | 1) & mask
        mh = (mh << 1) & mask
        pv = mh | (~(xv | ph) & mask)
        mv = ph & xv
    return score


def neighbours(s):
    for i in range(N):
        for c in A:
            if c != s[i]:
                yield s[:i] + c + s[i + 1:]
    for i in range(N):
        t = s[:i] + s[i + 1:]
        for k in range(N):
            if k != i:
                for c in A:
                    yield t[:k] + c + t[k:]


def rebuild(rec):
    copies = rec["copies"]
    score = lambda s: sum(max(dist(s, c) - 2, 0) * 100 + dist(s, c) for c in copies)
    seen = set()
    for start in copies:
        s = (start + A[0] * N)[:N]
        cur = score(s)
        while True:
            nxt = min(neighbours(s), key=score)
            if score(nxt) >= cur:
                break
            s, cur = nxt, score(nxt)
        if s in seen:
            continue
        seen.add(s)
        for t in (s, *neighbours(s)):
            if zlib.crc32(t.encode()) == rec["crc32"] and all(dist(t, c) <= 2 for c in copies):
                return t
    raise SystemExit(f"inscription {rec['index']} not rebuilt")


ans1 = "".join(rebuild(r) for r in sorted(j["records"], key=lambda r: r["index"]))
print(ans1)
open("prev_s4.txt", "w", newline="").write(ans0 + "\n" + ans1)
