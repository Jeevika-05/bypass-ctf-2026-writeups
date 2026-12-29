"""Survey the ASHN2 image: header, and per-sector magic / CRC check."""
import sys, zlib, collections, re
d = open(sys.argv[1], 'rb').read()
print('size', len(d), 'sectors', len(d) // 512)
print(d[:0x140])
kinds = collections.defaultdict(list)
for i in range(len(d) // 512):
    s = d[i*512:(i+1)*512]
    if s == bytes(512):
        kinds['zero'].append(i); continue
    ok = zlib.crc32(s[:-4]) == int.from_bytes(s[-4:], 'big')
    m = s[:4]
    tag = m.decode() if re.fullmatch(rb'[A-Z0-9]{4}', m) else '?'
    kinds[(tag, ok)].append(i)
for k, v in kinds.items():
    print(k, len(v), v[:15])
    if k != 'zero':
        s = d[v[0]*512:v[0]*512+512]
        print('   ', s.rstrip(b'\0')[:120].hex(), '| tail', s[-24:].hex())
        print('   ', s[:120])
