"""Stage 1 / Archive of Echoes: rebuild the genuine block chain."""
import glob, struct, zlib, json, hashlib, collections
base = 'work/s01/r2/'
card = json.load(open(base + 'directory-card.json'))
cands = []
for f in sorted(glob.glob(base + 'fragments/*.bin')):
    b = open(f, 'rb').read()
    for rev in 'AB':
        if rev == 'A': tag, ordn, n, crc = struct.unpack('<BBHI', b[:8])
        else: crc, ordn, tag, n = struct.unpack('>IBBH', b[:8])
        if n != len(b) - 8 or n % 2: continue
        k = (tag ^ (ordn * 29)) & 255
        p = bytes(x ^ k for x in b[8:])
        pairs = [(p[i], p[i+1]) if rev == 'A' else (p[i+1], p[i]) for i in range(0, n, 2)]
        if any(c == 0 for c, v in pairs): continue
        delta = b''.join(bytes([v]) * c for c, v in pairs)
        out, prev = bytearray(), 0
        for x in delta:
            prev ^= x; out.append(prev)
        if zlib.crc32(out) == crc:
            cands.append((tag, ordn, crc, bytes(out), f))
print('valid blocks', len(cands))
by = collections.defaultdict(list)
for c in cands: by[(c[0], c[1])].append(c)
n = card['blocks']
def walk(i, tag, chain):
    if i == n:
        data = b''.join(c[3] for c in chain)
        if chain[-1][2] == card['terminal_crc32'] and hashlib.sha256(data).hexdigest() == card['archive_sha256']:
            yield data
        return
    for c in by[(tag, i % 8)]:
        yield from walk(i + 1, c[2] & 255, chain + [c])
for data in walk(0, 0, []):
    print(data)
    open(base + 'answer.txt', 'wb').write(data); break
