"""Stage 40: Sheared Codebook (serializer recovery + Hamming) and Broken Telegraph (burst repair + canonical Huffman)."""
import json, zlib, itertools
cal = json.load(open('work/s40/r1/codebook-calibration.json')); cap = json.load(open('work/s40/r1/capture.json'))
def enc(nib):
    w = [0]*8
    w[3], w[5], w[6], w[7] = (nib >> 3 & 1, nib >> 2 & 1, nib >> 1 & 1, nib & 1)
    for p in (1, 2, 4): w[p] = sum(w[i] for i in range(1, 8) if i & p and i != p) & 1
    return w[1:]
tr = [(enc(n), o) for n, o in cal['training']]
perm, pol = [], []
for j in range(7):
    sc, i, p = max((sum(c[i] ^ p == o[j] for c, o in tr), i, p) for i in range(7) for p in (0, 1))
    perm.append(i); pol.append(p); print('exported', j, '<- canonical', i, 'polarity', p, sc, len(tr))
assert sorted(perm) == list(range(7))
W = cap['word_count']; bits = cap['bits']; tag = {t['tag']: t['actual_plane'] for t in cal['plane_tags']}
planes = {tag[name]: bits[s*W:(s+1)*W] for s, name in enumerate(cap['planes'])}
nibs = []
for w in range(W):
    c = [0]*8
    for j in range(7): c[perm[j]+1] = int(planes[j][w]) ^ pol[j]
    syn = 0
    for i in range(1, 8):
        if c[i]: syn ^= i
    if syn: c[syn] ^= 1
    nibs.append(c[3] << 3 | c[5] << 2 | c[6] << 1 | c[7])
data = bytes(nibs[i] << 4 | nibs[i+1] for i in range(0, W, 2))
print('crc', zlib.crc32(data[:-4]) == int.from_bytes(data[-4:], 'big'))
a1 = f"{data[:-4].decode()}|{','.join(map(str, perm))}|{''.join(map(str, pol))}"; print(a1)
t = json.load(open('work/s40/r2/telegraph.json'))
known = {k: v for k, v in t['partial_lengths'].items() if v is not None}
missing = sorted(k for k, v in t['partial_lengths'].items() if v is None)
tx = t['transmitted_bits']; n = len(tx); lanes = t['lanes']
bursts = [[(s, l) for l in t['burst_lengths'] for s in range(a, b - l + 1)] for a, b in t['burst_windows']]
sizes = [len(range(i, n, lanes)) for i in range(lanes)]
base = int(tx, 2)
flip = lambda s, l: ((1 << l) - 1) << (n - s - l)
sols = []
raws = []
for b1 in bursts[0]:
    for b2 in bursts[1]:
        fixed = format(base ^ flip(*b1) ^ flip(*b2), f'0{n}b')
        raw = [None]*n; off = 0
        for i in range(lanes):
            raw[i::lanes] = fixed[off:off+sizes[i]]; off += sizes[i]
        raws.append((''.join(raw), b1, b2))
for ass in itertools.permutations(t['erased_length_multiset']):
    lens = dict(known, **dict(zip(missing, ass)))
    code, prev, table = 0, 0, {}
    for ch, l in sorted(lens.items(), key=lambda kv: (kv[1], kv[0])):
        code <<= l - prev; table[format(code, f'0{l}b')] = ch; code += 1; prev = l
    for raw, b1, b2 in raws:
        out, cur = [], ''
        for bit in raw:
            cur += bit
            if cur in table:
                out.append(table[cur]); cur = ''
                if len(out) > t['plaintext_length']: break
            elif len(cur) > 8: break
        else:
            if not cur and len(out) == t['plaintext_length'] and zlib.crc32(''.join(out).encode()) == t['crc32']:
                sols.append((''.join(out), b1, b2, dict(zip(missing, ass))))
print('solutions', len(sols), sols[:2])
text, b1, b2, m = sols[0]
a2 = f"{text}|{b1[0]}:{b1[1]},{b2[0]}:{b2[1]}|{','.join(f'{k}:{m[k]}' for k in sorted(m))}"
open('work/s40/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
