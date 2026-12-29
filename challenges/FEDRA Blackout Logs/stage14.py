# Stage 14: circular de Bruijn assembly checked against paired reads, and a 3-budget knapsack
import itertools, json, sys
from collections import Counter

sys.setrecursionlimit(5000)
j = json.load(open("stage14/r0/short-reads.json"))
bridges = json.load(open("stage14/r0/paired-reads.json"))["bridges"]
K, L, depth = j["k"], j["length"], j["nominal_depth"]


def rc(s):
    return s[::-1].translate(str.maketrans("ACGT", "TGCA"))


count = Counter(min(r, rc(r)) for r in j["reads"])
left = {k: round(n / depth) for k, n in count.items() if round(n / depth) > 0}
print("windows by multiplicity:", sum(left.values()), "expected", L)

found = set()


def satisfied(seq):
    ring = seq + seq[:80]
    for b in bridges:
        d = b["start_distance"]
        ok = any(ring[i:i + K] == a and ring[(i + d) % L:(i + d) % L + K] == c
                 for a, c in ((b["left"], b["right"]), (rc(b["right"]), rc(b["left"])))
                 for i in range(L))
        if not ok:
            return False
    return True


def walk(seq, n):
    if len(found) > 1:
        return
    if n == L:
        ring = seq[:L]
        if seq[L:] == ring[:len(seq) - L] and satisfied(ring):
            found.add(ring)
        return
    for c in "ACGT":
        kmer = seq[-(K - 1):] + c
        key = min(kmer, rc(kmer))
        if left.get(key):
            left[key] -= 1
            walk(seq + c, n + 1)
            left[key] += 1


anchor = j["anchor"]
left[min(anchor, rc(anchor))] -= 1
walk(anchor, 1)
assert len(found) == 1, len(found)
ans0 = found.pop()
print(ans0)

j = json.load(open("stage14/r1/budgets.json"))
items, budget = sorted(j["items"], key=lambda i: i["id"]), j["budgets"]


def subsets(part):
    out = [((0, 0, 0), 0, ())]
    for it in part:
        out += [(tuple(a + b for a, b in zip(c, it["costs"])), v + it["value"], ids + (it["id"],))
                for c, v, ids in out]
    return out


half = len(items) // 2
second = sorted(subsets(items[half:]), key=lambda s: -s[1])
best = (0, ())
for c, v, ids in subsets(items[:half]):
    room = [b - x for b, x in zip(budget, c)]
    if min(room) < 0:
        continue
    for c2, v2, ids2 in second:
        if v + v2 < best[0]:
            break
        if all(x <= r for x, r in zip(c2, room)):
            cand = (v + v2, ids + ids2)
            if cand[0] > best[0] or cand[1] < best[1]:
                best = cand
ans1 = f"{best[0]}|" + ",".join(best[1])
print(ans1)
open("prev_s15.txt", "w", newline="").write(ans0 + "\n" + ans1)
