import json, sys, base64, hashlib
d = json.load(open(sys.argv[1])); ev = {e['name']: e for e in d['observations']}
card = ev['card.json']['json']; raw = base64.b64decode(ev['film.ppm']['json'] if isinstance(ev['film.ppm'].get('json'), str) else ev['film.ppm']['base64'])
print(card['calibration'][:2], card['row_left_shifts'], raw[:20])
hdr = raw.split(b'\n', 3); W, H = map(int, hdr[1].split()); px = hdr[3][:W * H * 3]
print(W, H, len(px))
protos = [(sum(c['samples'][k][0] for k in range(len(c['samples']))) / len(c['samples']), c['nibble']) for c in card['calibration']] if isinstance(card['calibration'][0]['samples'][0], list) else [(sum(c['samples']) / len(c['samples']), c['nibble']) for c in card['calibration']]
print(sorted(protos))
rows = []
for y in range(H):
    row = []
    for x in range(W):
        r = px[(y * W + x) * 3]; row.append(min(protos, key=lambda p: abs(p[0] - r))[1])
    sh = card['row_left_shifts'][y] % W
    # the film row was shifted left by sh -> undo by rotating right
    rows.append(row[-sh:] + row[:-sh] if sh else row)
nibs = [n for r in rows for n in r]
data = bytes((nibs[i] << 4) | nibs[i + 1] for i in range(0, len(nibs), 2))
h = hashlib.sha256(data[:card['size']]).hexdigest() == card['archive_sha256']; print(h)
ans = data[256:304].decode(); print(ans); open(sys.argv[2], 'w').write(ans)
