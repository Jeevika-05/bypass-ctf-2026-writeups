import json, base64, zlib, hashlib, collections, struct
d = json.load(open('work/pages/p3.json'))
ev = {e['name']: e for e in d['evidence']}
card = ev['archive-card.json']['json']
cal = ev['codec-calibration.json']['json']
table = [None] * 95
for w in cal['witnesses']:
    c = collections.Counter(w['observations']).most_common(1)[0]
    assert c[1] >= 3
    table[w['index']] = chr(c[0])
assert sorted(table) == sorted(chr(x) for x in cal['possible_characters']), 'table not a permutation'
def decode_file(raw):
    crc, size, prev = struct.unpack('>IHB', raw[:7]); body = raw[7:]
    if len(body) % 2: return None
    idx = []
    for i in range(0, len(body), 2):
        n, k = body[i], body[i + 1]
        if n == 0 or k >= 95: return None
        idx += [k] * n
    if len(idx) != size: return None
    t = list(table); L = []
    for k in idx:
        ch = t.pop(k); t.insert(0, ch); L.append(ch)
    L = ''.join(L)
    # inverse cyclic BWT for each primary row
    n = len(L)
    order = sorted(range(n), key=lambda i: (L[i], i))  # stable: F column -> L index
    res = []
    for row in range(n):
        out = []; p = row
        for _ in range(n):
            p = order[p]; out.append(L[p])
        s = ''.join(out)
        # rotation starting at row: out is row text rotated by 1? test both
        for cand in (s, s[-1] + s[:-1]):
            if zlib.crc32(cand.encode()) == crc:
                res.append(cand)
    return (crc, prev, set(res))
good = collections.defaultdict(set); bad = 0
for name, e in ev.items():
    if not name.startswith('weaves'): continue
    r = decode_file(base64.b64decode(e['base64']))
    if r and r[2]:
        for s in r[2]: good[s[:2]].add((s, r[1]))
    else: bad += 1
print('bad files', bad, 'chunks', len(good))
for k in sorted(good): print(k, len(good[k]), [ (s[:20],p) for s,p in good[k]][:2])
msgs = []; prevcrc = None
for k in sorted(good):
    s, p = next(iter(good[k]))
    c = zlib.crc32(s.encode())
    if prevcrc is not None: assert p == prevcrc & 0xff, (k, p, prevcrc & 0xff)
    prevcrc = c; msgs.append(s[3:])
print('terminal crc', prevcrc == card['terminal_crc32'])
ans = ''.join(msgs)
print(hashlib.sha256(ans.encode()).hexdigest() == card['archive_sha256'], len(ans))
print(ans); open('work/pages/a3.txt', 'w').write(ans)
