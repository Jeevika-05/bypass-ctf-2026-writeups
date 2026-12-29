#!/usr/bin/env python3
"""Stage 1 of Boston Ash Archive: rebuild the inner SQLite volume from the sector table.
python -E -P solve.py   -> work/inner.sqlite"""
import hashlib, itertools, json, random, sqlite3, zlib
from collections import Counter
from pathlib import Path

here = Path(__file__).resolve().parent
con = sqlite3.connect((here / "work" / "Boston_Ash_Archive.sqlite").as_uri() + "?mode=ro", uri=True)
vol = json.loads(con.execute("select value from volume").fetchone()[0])
P, K, LANE = vol["address_modulus"], vol["stripe_data_lanes"], vol["lane_bytes"]


def mul(a, b):
    r = 0
    while b:
        if b & 1:
            r ^= a
        a <<= 1
        if a & 0x100:
            a ^= 0x11B
        b >>= 1
    return r


MUL = [bytes(mul(a, b) for b in range(256)) for a in range(256)]
INV = [0] + [next(b for b in range(1, 256) if MUL[a][b] == 1) for a in range(1, 256)]


def power(x, j):
    r = 1
    for _ in range(j):
        r = MUL[r][x]
    return r


# 1. address map tag = a*logical + b
probes = con.execute("select logical, tag from address_probe").fetchall()
best = (0, 0, 0)
for (l1, t1), (l2, t2) in itertools.combinations(probes, 2):
    if l1 == l2:
        continue
    a = (t1 - t2) * pow(l1 - l2, -1, P) % P
    b = (t1 - a * l1) % P
    hits = sum((a * l + b) % P == t for l, t in probes)
    best = max(best, (hits, a, b))
hits, a, b = best
print(f"address: a={a} b={b}, {hits}/{len(probes)} probes")

# 2. evaluation point of each station
rows = con.execute("select station, power, value from field_probe").fetchall()
point = {}
for s in range(vol["physical_stations"]):
    mine = [(j, v) for st, j, v in rows if st == s]
    score = sorted(((sum(power(x, j) == v for j, v in mine), x) for x in range(1, 256)), reverse=True)
    assert score[0][0] > score[1][0], (s, score[:3])
    point[s] = score[0][1]
print("points:", point, "false probes:", sum(power(point[s], j) != v for s, j, v in rows))

# 3. bus: physical[i] = logical[perm[i]] ^ mask[i] ^ i   (tag = station = offset = 0)
bus = con.execute("select logical, physical from bus_probe").fetchall()
perm, mask = [], []
for i in range(8):
    votes = Counter((p, phys[i] ^ log[p] ^ i) for log, phys in bus for p in range(8))
    (p, m), n = votes.most_common(1)[0]
    perm.append(p), mask.append(m)
    assert n > len(bus) // 2, (i, n)
assert sorted(perm) == list(range(8))
print("bus: perm", perm, "mask", mask,
      "false cells:", sum(phys[i] != log[perm[i]] ^ mask[i] ^ i for log, phys in bus for i in range(8)))


def descramble(body, tag, station):
    out = bytearray(len(body))
    for off in range(0, len(body), 8):
        for i in range(8):
            out[off + perm[i]] = body[off + i] ^ mask[i] ^ ((tag * 17 + station * 11 + off + i) & 255)
    return bytes(out)


def inverse_vandermonde(stations):
    m = [[power(point[s], j) for j in range(K)] + [int(r == c) for c in range(K)]
         for r, s in enumerate(stations)]
    for c in range(K):
        piv = next(r for r in range(c, K) if m[r][c])
        m[c], m[piv] = m[piv], m[c]
        iv = INV[m[c][c]]
        m[c] = [MUL[v][iv] for v in m[c]]
        for r in range(K):
            if r != c and m[r][c]:
                f = m[r][c]
                m[r] = [u ^ MUL[f][v] for u, v in zip(m[r], m[c])]
    return [row[K:] for row in m]


def interpolate(stations, lanes, cache={}):
    inv = cache.get(stations) or cache.setdefault(stations, inverse_vandermonde(stations))
    out = bytearray()
    for row in inv:
        acc = 0
        for f, lane in zip(row, lanes):
            acc ^= int.from_bytes(lane.translate(MUL[f]), "big")
        out += acc.to_bytes(LANE, "big")
    return bytes(out)


# 4. choose, per stripe, the sector copies whose reconstruction matches the trusted digest
sectors = {}
for tag, station, body, crc in con.execute("select tag, station, body, checksum from sectors"):
    if zlib.crc32(body) == crc:
        sectors.setdefault(tag, {}).setdefault(station, set()).add(body)
stripes, stale = {}, Counter()
for tag, digest in con.execute("select tag, digest from stripe_hash"):
    avail = {s: [descramble(x, tag, s) for x in sorted(v)] for s, v in sectors.get(tag, {}).items()}
    found = None
    for subset in itertools.combinations(sorted(avail), K):
        for lanes in itertools.product(*(avail[s] for s in subset)):
            data = interpolate(subset, lanes)
            if hashlib.sha256(data).digest() == digest:
                found = data
                break
        if found:
            break
    assert found, (tag, {s: len(v) for s, v in avail.items()})
    stripes[(tag - b) * pow(a, -1, P) % P] = found

order = sorted(stripes)
print("stripes:", len(order), "logical range", order[0], order[-1])
blob = b"".join(stripes[i] for i in order)[:vol["compressed_bytes"]]
inner = zlib.decompress(blob)
assert hashlib.sha256(inner).hexdigest() == vol["inner_sha256"]
(here / "work" / "inner.sqlite").write_bytes(inner)
print("wrote work/inner.sqlite", len(inner), "bytes, sha256 ok")
