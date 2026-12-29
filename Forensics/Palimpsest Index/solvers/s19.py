"""Solvers for record 19 puzzle types."""
import collections
import json
import sys
import zlib


def rc(s):
    return s[::-1].translate(str.maketrans("ACGT", "TGCA"))


def circular_bloom(header, files):
    d = json.loads(files["short-reads.json"])
    bridges = json.loads(files["paired-reads.json"])["bridges"]
    n, k, depth, anchor = d["length"], d["k"], d["nominal_depth"], d["anchor"]
    counts = collections.Counter(min(r, rc(r)) for r in d["reads"])
    left = {kmer: (v + depth // 2) // depth for kmer, v in counts.items()}
    left = {kmer: m for kmer, m in left.items() if m}
    assert sum(left.values()) == n, (sum(left.values()), n)
    sys.setrecursionlimit(10000)
    found = set()

    def satisfied(seq):
        ring = seq + seq[:k - 1]
        pos = collections.defaultdict(set)
        for i in range(n):
            pos[ring[i:i + k]].add(i)
        for b in bridges:
            gap = b["start_distance"]
            options = ((b["left"], b["right"]), (rc(b["right"]), rc(b["left"])))
            if not any((i + gap) % n in pos.get(r, ()) for l, r in options for i in pos.get(l, ())):
                return False
        return True

    def walk(seq, last):
        assert len(found) < 2
        if len(seq) == n + k - 1:
            if seq[n:] == anchor[:k - 1] and satisfied(seq[:n]):
                found.add(seq[:n])
            return
        for base in "ACGT":
            nxt = last[1:] + base
            key = min(nxt, rc(nxt))
            if left.get(key):
                left[key] -= 1
                walk(seq + base, nxt)
                left[key] += 1

    left[min(anchor, rc(anchor))] -= 1
    walk(anchor, anchor)
    assert len(found) == 1, len(found)
    return found.pop()


def unwritten_parities(header, files):
    d = json.loads(files["parity-card.json"])
    size = d["width"] ** 2
    known = {int(i): v for i, v in d["known"].items()}
    rows = []
    for obs in d.get("parities") or d["observations"]:
        cells, value = (obs["cells"], obs["parity"])
        mask = 0
        for c in cells:
            if c in known:
                value ^= known[c]
            else:
                mask ^= 1 << c
        rows.append((mask, value))
    pivots = {}
    for mask, value in rows:
        for bit, (m, v) in pivots.items():
            if mask >> bit & 1:
                mask, value = mask ^ m, value ^ v
        if not mask:
            assert not value
            continue
        bit = mask.bit_length() - 1
        pivots = {b: (m ^ mask, v ^ value) if m >> bit & 1 else (m, v) for b, (m, v) in pivots.items()}
        pivots[bit] = (mask, value)
    for bit, (mask, value) in pivots.items():
        if mask == 1 << bit:
            known[bit] = value
    assert len(known) == size, size - len(known)
    out = "".join(str(known[i]) for i in range(size))
    assert zlib.crc32(out.encode()) == d["checksum"]
    return out


SOLVERS = {"Circular Bloom: Repeated Islands": circular_bloom, "Unwritten Parities": unwritten_parities}
