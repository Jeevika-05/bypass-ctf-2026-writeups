import json, sys, base64, zlib, hashlib, collections
obs = {e['name']: e['json'] for e in json.load(open(sys.argv[1]))['observations']}
card, recs = obs['card.json'], obs['records.json']
STD = card['canonical_alphabet']; mp = {}
for ex in card['examples']:
    std = base64.b32encode(bytes.fromhex(ex['raw'])).decode().rstrip('=')
    assert len(std) == len(ex['encoded']), (len(std), len(ex['encoded']))
    for a, b in zip(std, ex['encoded']):
        assert mp.setdefault(b, a) == a, 'conflict'
print(len(mp), 'symbols learned')
good = {}
for r in recs:
    if zlib.crc32(r['content'].encode()) == r['crc32']: good.setdefault(r['order'], set()).add(r['content'])
print(sorted(good), {k: len(v) for k, v in good.items()})
assert all(len(v) == 1 for v in good.values())
s = ''.join(next(iter(good[k])) for k in sorted(good))
std = ''.join(mp[c] for c in s); std += '=' * (-len(std) % 8)
data = base64.b32decode(std); print(len(data), card['size'])
data = data[:card['size']]
print(hashlib.sha256(data).hexdigest() == card['archive_sha256'])
ans = data[256:304].decode('ascii'); print(ans); open(sys.argv[2], 'w').write(ans)
