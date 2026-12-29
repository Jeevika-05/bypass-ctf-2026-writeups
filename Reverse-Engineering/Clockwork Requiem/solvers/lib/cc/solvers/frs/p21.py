import json, hashlib, zlib, collections
j = json.load(open('work/pages/p21.json'))['evidence'][0]['json']
by = collections.defaultdict(list)
for s, key, prev0, st, crc in j['rows']: by[s].append((key, prev0, st, crc))
out = ''
for s in sorted(by):
    rs = by[s]; assert len({(r[0], r[1], r[3]) for r in rs}) == 1
    key, prev0, _, crc = rs[0]
    st = [collections.Counter(r[2][i] for r in rs).most_common(1)[0][0] for i in range(8)]
    pl = []; prev = prev0
    for b in st:
        p = b ^ prev ^ key; pl.append(p); prev = p
    ok = zlib.crc32(bytes(pl)) == crc
    print(s, len(rs), ok, bytes(pl)); assert ok
    out += bytes(pl).decode('ascii')
print(out, hashlib.sha256(out.encode()).hexdigest() == j['answer_sha256'])
open('work/pages/a21.txt', 'w').write(out)
