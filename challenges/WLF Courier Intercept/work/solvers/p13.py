import json,base64,zlib,hashlib
o=json.load(open('page13.json'))['evidence']
card=o[0]['json'];recs=o[1]['json']
std=card['canonical_alphabet']
m={}
for ex in card['examples']:
    s=base64.b32encode(bytes.fromhex(ex['raw'])).decode().rstrip('=')
    assert len(s)==len(ex['encoded'])
    for a,b in zip(s,ex['encoded']):
        assert m.setdefault(b,a)==a
print(len(m),sorted(m.items()))
good={}
for r in recs:
    if zlib.crc32(r['content'].encode())==r['crc32']: good.setdefault(r['order'],set()).add(r['content'])
print({k:len(v) for k,v in good.items()})
assert all(len(v)==1 for v in good.values()) and sorted(good)==list(range(len(good)))
enc=''.join(next(iter(good[i])) for i in sorted(good))
std_s=''.join(m[c] for c in enc)
std_s+= '='*(-len(std_s)%8)
data=base64.b32decode(std_s)
print(len(data),card['size'],hashlib.sha256(data).hexdigest()==card['archive_sha256'])
ans=data[256:304].decode();print(ans);open('ans/13.txt','w').write(ans)
