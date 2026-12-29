import sys, struct, re
d = open(sys.argv[1], 'rb').read()
print(len(d))
for tag in (b'CVM3', b'HEAD', b'ASMB', b'PROG', b'TERM', b'TRCE', b'CV\x50', b'CV\x00'):
    print(tag, [m.start() for m in re.finditer(re.escape(tag), d)][:20])
off = 4
while off + 8 <= len(d):
    tag = d[off:off+4]; n = struct.unpack('>I', d[off+4:off+8])[0]
    print(hex(off), tag, n, d[off+8+n:off+8+n+4].hex())
    off += 8 + n
