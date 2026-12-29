import json, sys, base64, struct, zlib, hashlib, collections
obs = json.load(open(sys.argv[1]))['observations']
card = [e for e in obs if e['name'] == 'directory-card.json'][0]['json']
frs = [base64.b64decode(e['base64']) for e in obs if e['name'].startswith('fragments/')]
cands = collections.defaultdict(set)  # (ordinal, parent) -> {(crc, plaintext)}
def undo(payload, key, rev):
    w = bytes(b ^ key for b in payload)
    if len(w) % 2: return None
    out = bytearray()
    for i in range(0, len(w), 2):
        cnt, val = (w[i], w[i + 1]) if rev == 'A' else (w[i + 1], w[i])
        if cnt == 0: return None
        out += bytes([val]) * cnt
    pl = bytearray(); prev = 0
    for d in out: p = d ^ prev; pl.append(p); prev = p
    return bytes(pl)
for f in frs:
    if len(f) < 8: continue
    for rev in 'AB':
        if rev == 'A': parent, ordn, ln, crc = struct.unpack('<BBHI', f[:8])
        else: crc, ordn, parent, ln = struct.unpack('>IBBH', f[:8])
        if ln != len(f) - 8: continue
        pl = undo(f[8:], (parent ^ (ordn * 29)) & 255, rev)
        if pl is not None and zlib.crc32(pl) == crc: cands[(ordn, parent)].add((crc, pl))
print(len(frs), 'fragments;', sum(len(v) for v in cands.values()), 'valid (ordinal,parent) candidates')
N = card['blocks']; sols = []
def dfs(pos, parent, chain):
    if pos == N:
        if chain[-1][0] == card['terminal_crc32']:
            data = b''.join(p for _, p in chain)
            if hashlib.sha256(data).hexdigest() == card['archive_sha256']: sols.append(data)
        return
    for crc, pl in cands.get((pos % 8, parent), ()):
        dfs(pos + 1, crc & 255, chain + [(crc, pl)])
dfs(0, 0, [])
print('solutions', len(sols))
if sols:
    print(sols[0][:300]); open(sys.argv[2], 'wb').write(sols[0])
