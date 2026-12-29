#!/usr/bin/env python3
# nARC record chain: python3 chain.py  (reads work/nARC_bytes.bin, work/dispatch.txt)
import struct, zlib, hashlib, json, sys, os
by = open('work/nARC_bytes.bin', 'rb').read()
recs = []; i = 0
while i + 4 <= len(by) and len(recs) < 17:
    n = struct.unpack('<I', by[i:i + 4])[0]; recs.append(by[i + 4:i + 4 + n]); i += 4 + n
print(len(recs), [len(r) for r in recs], 'rest', len(by) - i)
def dec(seq, prev, ct, domain=b'QB'):
    ks = hashlib.shake_256(domain + struct.pack('>I', seq) + prev).digest(len(ct))
    return zlib.decompress(bytes(a ^ b for a, b in zip(ct, ks)))
def parse(pt):
    assert pt[:4] == b'NRC4'; i = 4; out = []
    while i < len(pt):
        n = struct.unpack('<I', pt[i:i + 4])[0]; out.append(pt[i + 4:i + 4 + n]); i += 4 + n
    return out
if __name__ == '__main__':
    prev = open('work/dispatch.txt', 'rb').read()
    pt = dec(1, prev, recs[0]); print(pt[:300])
