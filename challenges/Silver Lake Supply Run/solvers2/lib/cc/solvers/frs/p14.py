import json, base64, zlib, hashlib
d = json.load(open('work/pages/p14.json'))
card = d['evidence'][0]['json']; B = card['block_bytes']
st = {}
for e in d['evidence'][1:]:
    r = base64.b64decode(e['base64'])
    if zlib.crc32(r[:-4]) != int.from_bytes(r[-4:], 'big'): print('bad crc', e['name']); continue
    s, lane, blk = int.from_bytes(r[:2], 'big'), r[2], r[3:-4]
    assert len(blk) == B
    st.setdefault(s, {})[lane] = blk
out = b''
for s in sorted(st):
    lanes = st[s]; print(s, sorted(lanes))
    miss = [l for l in range(7) if l not in lanes]
    if miss and miss[0] < 6:
        x = bytes(B)
        for l, b in lanes.items():
            if l != miss[0]: x = bytes(p ^ q for p, q in zip(x, b))
        lanes[miss[0]] = x
    for l in range(6): out += lanes[l]
data = out.rstrip(b'\0')
print(len(data), card['size'], hashlib.sha256(data).hexdigest() == card['archive_sha256'])
ans = data[256:304].decode('ascii'); print(ans)
open('work/pages/a14.txt', 'w').write(ans)
