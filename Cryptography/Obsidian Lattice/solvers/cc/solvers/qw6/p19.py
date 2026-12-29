import json, base64, hashlib, zlib, struct, collections
j = json.load(open('work/pages/p19.json'))['evidence'][0]['json']
print({k: (v if k != 'image' else len(v)) for k, v in j.items()})
img = base64.b64decode(j['image']); M = bytes.fromhex('9d5352')
recs = []; i = 0
while True:
    i = img.find(M, i)
    if i < 0: break
    try:
        s = i + 3
        seq = struct.unpack('>H', img[s:s + 2])[0]; nonce = img[s + 2:s + 6]; parent = img[s + 6:s + 22]; pl = img[s + 22]
        payload = img[s + 23:s + 23 + pl]; dig = img[s + 23 + pl:s + 39 + pl]; crc = struct.unpack('>I', img[s + 39 + pl:s + 43 + pl])[0]
        body = img[s:s + 39 + pl]
        if len(dig) == 16 and zlib.crc32(body) == crc and hashlib.sha256(img[s:s + 23 + pl]).digest()[:16] == dig:
            recs.append(dict(off=i, seq=seq, parent=parent, payload=payload, digest=dig, nonce=nonce))
    except Exception as e: pass
    i += 1
print(len(recs), collections.Counter(r['seq'] for r in recs))
for r in sorted(recs, key=lambda r: r['seq'])[:3]: print(r['seq'], r['parent'].hex(), r['digest'].hex(), r['payload'])
json.dump([{**r, 'parent': r['parent'].hex(), 'digest': r['digest'].hex(), 'nonce': r['nonce'].hex(), 'payload': r['payload'].hex()} for r in recs], open('work/pages/p19_recs.json', 'w'))
by = {}
for r in recs: by.setdefault(r['digest'].hex(), []).append(r)
cur = j['terminal']; chain = []
while cur != '00' * 16:
    c = by[cur]; assert len(c) == 1; chain.append(c[0]); cur = c[0]['parent'].hex()
chain.reverse(); print([r['seq'] for r in chain])
ans = b''.join(r['payload'] for r in chain).decode('ascii')
print(ans, hashlib.sha256(ans.encode()).hexdigest() == j['answer_sha256'])
open('work/pages/a19.txt', 'w').write(ans)
