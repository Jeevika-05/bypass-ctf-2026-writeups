"""Find the true record length of each sector type by locating its CRC32."""
import sys, zlib, collections
d = open(sys.argv[1], 'rb').read()
res = collections.defaultdict(collections.Counter)
tags = collections.defaultdict(list)
for i in range(len(d) // 512):
    s = d[i*512:(i+1)*512]
    if s == bytes(512): continue
    t = s[:4] if s[:4] in (b'PLF2', b'HIX2', b'CLK2', b'PLV4', b'PLX4', b'ASHN') else b'?'
    hits = [n for n in range(4, 509) if zlib.crc32(s[:n]) == int.from_bytes(s[n:n+4], 'big')]
    res[t][tuple(hits)[:3]] += 1
    tags[t].append((i, hits))
for t, c in res.items():
    print(t, c.most_common(6))
q = [i for i, _ in tags[b'?']]
print('unknown first', q[:40])
print('unknown range', q[0], q[-1], 'count', len(q))
pre = collections.Counter(d[i*512:i*512+4] for i in q)
print('common 4-byte prefixes among unknown', pre.most_common(10))
