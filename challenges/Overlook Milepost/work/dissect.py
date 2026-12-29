"""List PNG chunks, show trailing data and printable strings."""
import sys, struct, zlib, re
d = open(sys.argv[1], 'rb').read()
p = 8
while p + 8 <= len(d):
    n, t = struct.unpack('>I4s', d[p:p+8])
    body = d[p+8:p+8+n]
    ok = len(d) >= p+12+n and zlib.crc32(t+body) == struct.unpack('>I', d[p+8+n:p+12+n])[0]
    print(p, t, n, 'crc ok' if ok else 'CRC BAD', body[:200] if t != b'IDAT' else b'')
    p += 12 + n
    if t == b'IEND': break
print('end', p, 'len', len(d), 'trailing', len(d)-p)
print(d[p:p+600])
for s in re.findall(rb'[ -~]{8,}', d)[:80]:
    print(s[:200])
