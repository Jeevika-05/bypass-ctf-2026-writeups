"""Stage 53: Archive of Echoes (from s01) and Residue Mirror (from s02)."""
import glob, struct, zlib, json, hashlib, collections, itertools, math
base = 'work/s53/r1/'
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
    a1 = data.decode(); print(a1); break
o = json.load(open('work/s53/r2/observations.json'))
choice = []
for p, rs, rp, a, b, qt, ct in o['rows']:
    roots = [v for v in range(p) if (v*v - rs*v + rp) % p == 0]
    good = [v for v in roots if (a*v*v + b*v) % p == qt and (v**3 + 3*v + 5) % p == ct] or roots
    choice.append((p, good))
M = math.prod(p for p, _ in choice)
for vs in itertools.product(*[g for _, g in choice]):
    X = sum(v * (M // p) * pow(M // p, -1, p) for v, (p, _) in zip(vs, choice)) % M
    if X < 2**105 and hashlib.sha256(str(X).encode()).hexdigest() == o['answer_sha256']:
        a2 = str(X); break
print(a2)
open('work/s53/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
