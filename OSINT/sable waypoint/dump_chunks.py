import struct, sys, json
from pathlib import Path

path = Path(sys.argv[1])
data = path.read_bytes()
pos = 8
astr = []
while pos < len(data):
    length = struct.unpack(">I", data[pos:pos+4])[0]
    ctype = data[pos+4:pos+8]
    cdata = data[pos+8:pos+8+length]
    pos += 12 + length
    if ctype == b'tEXt':
        k, v = cdata.split(b'\x00', 1)
        print(f"=== tEXt: {k.decode()} (len={len(v)}) ===")
        print(v.decode('utf-8', 'replace'))
    elif ctype == b'aSTr':
        seq = struct.unpack(">I", cdata[:4])[0]
        astr.append((seq, cdata[4:]))
    if ctype == b'IEND':
        break

print(f"\n=== aSTr chunks: {len(astr)} ===")
astr.sort()
print(f"Seq range: {astr[0][0]} .. {astr[-1][0]}")
print(f"Total payload bytes: {sum(len(x[1]) for x in astr)}")
for seq, payload in astr[:5]:
    print(f"  seq={seq} len={len(payload)} head={payload[:16].hex()}")
