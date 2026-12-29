"""Stage 51: Textile Codec (from s34) and Carved Record Trail (from s38)."""
import json, glob, collections, struct, zlib, hashlib, itertools, base64
d = 'work/s51/r1/'
card = json.load(open(d + 'archive-card.json')); cal = json.load(open(d + 'codec-calibration.json'))
table = [None]*95
for w in cal['witnesses']: table[w['index']] = collections.Counter(w['observations']).most_common(1)[0][0]
assert sorted(table) == list(range(32, 127))
def ibwt(last, primary):
    order = sorted(range(len(last)), key=lambda i: (last[i], i))
    out = bytearray(); p = order[primary]
    for _ in range(len(last)):
        out.append(last[p]); p = order[p]
    return bytes(out)
blocks = []
for f in sorted(glob.glob(d + 'weaves/*.dat')):
    b = open(f, 'rb').read(); crc, size, parent = struct.unpack('>IHB', b[:7]); runs = b[7:]
    if len(runs) % 2: continue
    mtf, out, ok = list(table), bytearray(), True
    for i in range(0, len(runs), 2):
        n, idx = runs[i], runs[i+1]
        if not n or idx >= 95: ok = False; break
        for _ in range(n):
            c = mtf.pop(idx); mtf.insert(0, c); out.append(c)
    if not ok or len(out) != size: continue
    for pr in range(size):
        t = ibwt(out, pr)
        if zlib.crc32(t) == crc:
            blocks.append((t, crc, parent)); break
print('valid blocks', len(blocks))
uniq = {}
for t, crc, parent in blocks:
    if len(t) == 69 and t[2:3] == b'|' and t[:2].isdigit(): uniq[t, parent] = crc
def walk(i, tag, chain):
    if i == card['parts']:
        msg = b''.join(t[3:] for t, _ in chain)
        if chain[-1][1] == card['terminal_crc32']:
            for blob in (msg, b''.join(t for t, _ in chain)):
                if hashlib.sha256(blob).hexdigest() == card['archive_sha256']: yield msg
        return
    for (t, parent), crc in uniq.items():
        if int(t[:2]) in (i,) and parent == tag:
            yield from walk(i+1, crc & 255, chain + [(t, crc)])
starts = [walk(0, 0, [])]
a1 = next((m for g in starts for m in g), None)
a1 = a1.decode(); print(a1)
q = json.load(open('work/s51/r2/observations.json')); img = base64.b64decode(q['image'])
recs = {}; i = img.find(bytes.fromhex('9d5352'))
while i >= 0:
    s = i + 3
    if s + 23 <= len(img):
        n_ = img[s+22]; body = img[s:s+23+n_]; dg = img[s+23+n_:s+39+n_]; crc = img[s+39+n_:s+43+n_]
        if len(crc) == 4 and hashlib.sha256(body).digest()[:16] == dg and zlib.crc32(body + dg) == int.from_bytes(crc, 'big'):
            recs[dg] = (int.from_bytes(body[:2], 'big'), body[6:22], body[23:])
    i = img.find(bytes.fromhex('9d5352'), i + 1)
print('bytes', len(img), 'valid records', len(recs))
chain, dg = [], bytes.fromhex(q['terminal'])
while dg != bytes(16):
    seq, parent, payload = recs[dg]; chain.append((seq, payload)); dg = parent
chain.reverse()
print([s for s, _ in chain])
a2 = b''.join(p for _, p in chain).decode(); print(a2, hashlib.sha256(a2.encode()).hexdigest() == q['answer_sha256'])
open('work/s51/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
