"""Rebuild HIX2 payloads: find fragment pairs (A,B) from PLF2 that satisfy each record's SHA-256."""
import sys, zlib, hashlib, collections, pickle
d = open(sys.argv[1], 'rb').read()
rec = collections.defaultdict(list)
for i in range(len(d) // 512):
    s = d[i*512:(i+1)*512]
    n = {b'CLK2': 13, b'HIX2': 82, b'PLF2': 25}.get(s[:4])
    if n:
        rec[s[:4]].append((i, s[4:n], zlib.crc32(s[:n]) == int.from_bytes(s[n:n+4], 'big')))
frags = [(i, r[0], int.from_bytes(r[1:5], 'big'), r[5:], ok) for i, r, ok in rec[b'PLF2']]
hix = [(i, int.from_bytes(r[:2], 'big'), int.from_bytes(r[2:6], 'big'), r[6:14], r[14:46], r[46:78], r[:46]) for i, r, ok in rec[b'HIX2']]
clk = [(i, r[0], int.from_bytes(r[1:5], 'big'), int.from_bytes(r[5:9], 'big')) for i, r, ok in rec[b'CLK2']]
out = []
for sec, seq, tick, rid, prev, dig, head in hix:
    found = []
    for a in frags:
        ax = bytes(x ^ y for x, y in zip(a[3], prev[:16]))
        h = hashlib.sha256(head + ax)
        for b in frags:
            bx = bytes(x ^ y for x, y in zip(b[3], prev[16:]))
            g = h.copy(); g.update(bx)
            if g.digest() == dig:
                found.append((ax + bx, a, b))
    out.append(dict(sec=sec, seq=seq, tick=tick, id=rid, prev=prev, dig=dig, found=found))
pickle.dump(dict(hix=out, clk=clk, frags=frags), open('work/chain.pkl', 'wb'))
print('media', collections.Counter((f[1], f[4]) for f in frags))
print('solutions per record', collections.Counter(len(r['found']) for r in out))
digs = {r['dig']: r for r in out}
print('roots', [(r['seq'], r['prev'].hex()[:16]) for r in out if r['prev'] not in digs])
kids = collections.Counter(r['prev'] for r in out)
print('forks', [(digs[p]['seq'] if p in digs else None, c) for p, c in kids.items() if c > 1])
for r in sorted(out, key=lambda r: (r['seq'], r['tick']))[:12]:
    f = r['found']
    print(r['seq'], r['tick'], r['id'].hex(), f[0][0] if f else None, (f[0][1][1], f[0][1][2], f[0][2][1], f[0][2][2]) if f else '')
