import json, sys, base64, struct, hashlib, itertools
d = json.load(open(sys.argv[1])); ev = {e['name']: e for e in d['observations']}
card = ev['card.json']['json']; S = card['samples']; print(S[:2], card['size'])
def getb(e): return base64.b64decode(e['json'] if isinstance(e.get('json'), str) else e['base64'])
planes = []
for k in range(8):
    raw = getb(ev[f'planes/{k}.rle']); bits = []
    for i in range(0, len(raw), 5):
        b, cnt = raw[i], struct.unpack('<I', raw[i + 1:i + 5])[0]; bits += [b] * cnt
    planes.append(bits); 
print([len(p) for p in planes])
# calibration: exported bit j (LSB=0) = orig bit perm[j] ^ mask[j]
for order in ('lsb', 'msb'):
    bit = (lambda v, i: (v >> i) & 1) if order == 'lsb' else (lambda v, i: (v >> (7 - i)) & 1)
    perm = []; mask = []
    for j in range(8):
        best = max(((sum(1 for o, e in S if bit(e, j) == bit(o, i) ^ m), i, m) for i in range(8) for m in (0, 1)))
        perm.append(best[1]); mask.append(best[2])
    print(order, perm, mask, 'distinct', len(set(perm)) == 8)
    if len(set(perm)) != 8: continue
    n = len(planes[0]); out = bytearray(n)
    for byte_i in range(n):
        v = 0
        for j in range(8):
            exp_bit = planes[j][byte_i]; ob = exp_bit ^ mask[j]
            v |= ob << (perm[j] if order == 'lsb' else 7 - perm[j])
        out[byte_i] = v
    for var, data in (('plane j = export bit j', bytes(out)),):
        ok = hashlib.sha256(data[:card['size']]).hexdigest() == card['archive_sha256']; print(order, ok)
        if ok:
            ans = data[256:304].decode(); print(ans); open(sys.argv[2], 'w').write(ans); raise SystemExit
print('no match')
