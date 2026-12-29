#!/usr/bin/env python3
"""Static port of the code reached from reset in firefly_pager.bin.
Usage: python3 solve.py [firefly_pager.bin]"""
import struct, sys

fw = open(sys.argv[1] if len(sys.argv) > 1 else 'work/handout/firefly_pager.bin', 'rb').read()
word = lambda a: struct.unpack_from('<I', fw, a)[0]
rotl = lambda v, n: ((v << n) | (v >> (32 - n))) & 0xffffffff
M = 0xffffffff

def quarter_round(s):                       # 0x18 (ChaCha quarter round)
    a, b, c, d = s
    a = (a + b) & M; d = rotl(d ^ a, 16)
    c = (c + d) & M; b = rotl(b ^ c, 12)
    a = (a + b) & M; d = rotl(d ^ a, 8)
    c = (c + d) & M; b = rotl(b ^ c, 7)
    s[:] = a, b, c, d

key = 0xdec0ad42                            # built byte by byte at 0xfc-0x124

# 0x98: the keystream generator that feeds the output
s = [key, word(0xec), word(0xf0) ^ key, word(0xf4)]
for _ in range(4):
    quarter_round(s)
stream = bytearray()
for i in range(0x21):
    stream.append((s[i & 3] >> (8 * ((i >> 2) & 3))) & 0xff)
    if i & 3 == 3:
        quarter_round(s)

# 0x13e-0x15a: XOR with the table at *0x160, then write to 0x40000000
table = word(0x160)
print(bytes(stream[i] ^ fw[table + i] for i in range(0x21)).decode())

# 0x78: the decoy. Its buffer (sp+4) is never read again.
k = (key ^ word(0x74)) & 0xff
print('decoy, never sent:', bytes(fw[word(0x94) + i] ^ k for i in range(0x1c)).decode('latin1'))
