import json, base64, hashlib
d = json.load(open('work/pages/p18.json'))
cap = base64.b64decode(d['evidence'][0]['base64']); card = d['evidence'][1]['json']
cal = card['calibration']
cands = sorted(((sum(1 for x, y in cal if (m * x + b) % 256 == y), m, b) for m in range(1, 256, 2) for b in range(256)), reverse=True)[:3]
print(cands, len(cal), len(cap))
_, m, b = cands[0]; minv = pow(m, -1, 256)
out = bytearray(); prev = card['initial_feedback']
for e in cap:
    out.append((minv * (e - b) % 256) ^ prev); prev = e
print(len(out), hashlib.sha256(bytes(out)).hexdigest() == card['archive_sha256'], hashlib.sha256(bytes(out).rstrip(b'\0')[:card['size']]).hexdigest() == card['archive_sha256'])
ans = bytes(out[256:304]).decode('ascii'); print(ans)
open('work/pages/a18.txt', 'w').write(ans)
