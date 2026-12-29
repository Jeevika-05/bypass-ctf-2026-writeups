import json, base64, hashlib, itertools, collections
d = json.load(open('work/pages/p16.json'))
card = d['evidence'][0]['json']
lanes = [base64.b64decode(e['base64']) for e in d['evidence'][1:]]
print([len(l) for l in lanes], len(d['evidence']) - 1)
cal = [(bytes.fromhex(a), bytes.fromhex(b)) for a, b in card['calibration']]
# for emitted column j, find original position p and mask m with max support
pm = {}
for j in range(8):
    best = None
    for p in range(8):
        c = collections.Counter(o[p] ^ e[j] for o, e in cal).most_common(1)[0]
        if best is None or c[1] > best[2]: best = (p, c[0], c[1])
    pm[j] = best; print(j, best)
assert sorted(v[0] for v in pm.values()) == list(range(8))
n = len(lanes[0])
found = []
for perm in itertools.permutations(range(8)):  # perm[k] = emitted column of lane file k
    words = bytearray(8 * n)
    for k, j in enumerate(perm):
        p, m, _ = pm[j]
        for i in range(n): words[i * 8 + p] = lanes[k][i] ^ m
    data = bytes(words).rstrip(b'\0')[:]
    if hashlib.sha256(data).hexdigest() == card['archive_sha256']:
        found.append((perm, data))
print(len(found))
perm, data = found[0]; print(perm, len(data), card['size'])
ans = data[256:304].decode('ascii'); print(ans)
open('work/pages/a16.txt', 'w').write(ans)
