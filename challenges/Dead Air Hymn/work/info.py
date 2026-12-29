import struct, wave, sys
p = sys.argv[1]
d = open(p, 'rb').read()
print(len(d), d[:12])
i = 12
while i + 8 <= len(d):
    cid, n = d[i:i+4], struct.unpack('<I', d[i+4:i+8])[0]
    print(i, cid, n, d[i+8:i+8+min(n,64)] if cid not in (b'data',) else '')
    i += 8 + n + (n & 1)
print('end', i, 'trailing', len(d) - i)
w = wave.open(p)
print(w.getparams())
