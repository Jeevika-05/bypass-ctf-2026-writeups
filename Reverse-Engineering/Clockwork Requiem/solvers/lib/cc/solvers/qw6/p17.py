import json, base64, hashlib, zlib, struct
d = json.load(open('work/pages/p17.json'))
card = [e for e in d['evidence'] if e['name'] == 'card.json'][0]['json']
frames = {}
for e in d['evidence']:
    if 'base64' not in e: continue
    r = base64.b64decode(e['base64'])
    if len(r) < 12: continue
    seq, parent, ln, crc = struct.unpack('>HIHI', r[:12]); st = r[12:]
    if len(st) != ln: print('len mismatch', e['name']); continue
    key = (parent ^ (seq * 41)) & 255; prev = 0; pl = bytearray()
    for b in st:
        p = b ^ prev ^ key; pl.append(p); prev = p
    if zlib.crc32(bytes(pl)) != crc: print('crc bad', e['name'], seq); continue
    frames.setdefault(seq, {})[(parent, crc, bytes(pl))] = e['name']
print({s: len(v) for s, v in frames.items()})
out = b''; prevcrc = 0
for s in sorted(frames):
    assert len(frames[s]) == 1, s
    (parent, crc, pl), = frames[s]
    assert parent == prevcrc, s; prevcrc = crc; out += pl
print(len(out), prevcrc == card['terminal_crc'])
data = out.rstrip(b'\0'); print(len(data), hashlib.sha256(data).hexdigest() == card['archive_sha256'], hashlib.sha256(out[:card['size']]).hexdigest() == card['archive_sha256'])
ans = out[256:304].decode('ascii'); print(ans)
open('work/pages/a17.txt', 'w').write(ans)
