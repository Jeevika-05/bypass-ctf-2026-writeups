"""Stage 17: Balanced Severance (exhaustive) and Redundant Delta Log (CRC-checked column search)."""
import json, itertools, collections, zlib
g = json.load(open('work/s17/r1/partition.json')); n = g['vertices']
best = None
for rest in itertools.combinations(range(1, n), g['left_size'] - 1):
    L = (0,) + rest; s = set(L)
    if any(sum(v in s for v in q['vertices']) != q['left_count'] for q in g['quotas']): continue
    c = sum(w for a, b, w in g['edges'] if (a in s) != (b in s))
    if best is None or (c, L) < best: best = (c, L)
a1 = f"{best[0]}|{','.join(map(str, best[1]))}"
print(a1)
o = json.load(open('work/s17/r2/observations.json'))
groups = collections.defaultdict(list)
for seq, key, prev, stored, crc in o['rows']: groups[seq, key, prev, crc].append(stored)
assert len({k[0] for k in groups}) == len(groups)
text = b''
for (seq, key, prev, crc), reps in sorted(groups.items()):
    cols = [[v for v, _ in collections.Counter(c).most_common()] for c in zip(*reps)]
    hits = []
    for st in itertools.product(*cols):
        p, out = prev, bytearray()
        for x in st:
            p = x ^ key ^ p; out.append(p)
        if zlib.crc32(out) == crc and all(sum(a != b for a, b in zip(st, r)) <= 2 for r in reps):
            hits.append(bytes(out))
    assert len(hits) == 1, (seq, hits)
    text += hits[0]
a2 = text.decode()
print(a2)
open('work/s17/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
