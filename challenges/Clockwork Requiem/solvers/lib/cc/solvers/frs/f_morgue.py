import json, sys, base64, itertools, zlib, collections
d = json.load(open(sys.argv[1])); P = 257
card = [e for e in d['observations'] if e['name'] == 'rack-card.json'][0]['json']
groups = collections.defaultdict(list)
for e in d['observations']:
    if not e['name'].startswith('shards/'): continue
    raw = base64.b64decode(e['json']) if isinstance(e.get('json'), str) else base64.b64decode(e['base64'])
    sid = e['name'].split('/')[1].rsplit('.', 1)[0]
    tag = raw[:10].decode(); x = raw[10]; vals = [int.from_bytes(raw[11 + 2 * i:13 + 2 * i], 'big') for i in range(20)]
    groups[tag].append((sid, x, vals))
print({t: sorted(x for _, x, _ in g) for t, g in groups.items()})
def lagrange_coeffs(pts):  # pts [(x,y)] -> poly coeffs low->high mod P
    n = len(pts); coef = [0] * n
    for i, (xi, yi) in enumerate(pts):
        num = [1]; den = 1
        for j, (xj, _) in enumerate(pts):
            if j == i: continue
            num = [((num[k - 1] if k else 0) - xj * (num[k] if k < len(num) else 0)) % P for k in range(len(num) + 1)]
            den = den * (xi - xj) % P
        f = yi * pow(den, -1, P) % P
        for k in range(n): coef[k] = (coef[k] + f * num[k]) % P
    return coef
bad = []; rows_by_group = {}
for tag, shards in groups.items():
    found = None
    for pair in itertools.combinations(range(len(shards)), 2):
        good = [s for i, s in enumerate(shards) if i not in pair]
        if len(good) < 9: continue
        ok = True; coefs = []
        for col in range(20):
            pts = [(s[1], s[2][col]) for s in good[:8]]
            cf = lagrange_coeffs(pts)
            if any(c > 255 for c in cf): ok = False; break
            if any(sum(c * pow(s[1], k, P) for k, c in enumerate(cf)) % P != s[2][col] for s in good[8:]): ok = False; break
            coefs.append(cf)
        if ok: found = (pair, coefs); break
    if not found: print('no solution for group', tag); continue
    pair, coefs = found; bad += [shards[i][0] for i in pair]
    rows_by_group[tag] = bytes(coefs[col][r] for r in range(8) for col in range(20))
    print(tag, 'bad', [shards[i][0] for i in pair], rows_by_group[tag][:12])
frames = []
for tag, fr in rows_by_group.items():
    for idxb in (1, 2):
        idx = int.from_bytes(fr[:idxb], 'big'); ln = fr[idxb]; txt = fr[idxb + 1:idxb + 1 + ln]
        crc = int.from_bytes(fr[idxb + 1 + ln:idxb + 5 + ln], 'big')
        if zlib.crc32(fr[:idxb + 1 + ln]) == crc: frames.append((idx, txt.decode())); break
    else: print('frame crc fail', tag, fr[:30])
frames.sort(); print(frames)
ans = ''.join(t for _, t in frames) + '|' + ','.join(sorted(bad)); print(ans)
open(sys.argv[2], 'w').write(ans)
