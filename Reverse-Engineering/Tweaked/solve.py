#!/usr/bin/env python3
"""Invert the real check in main(). Usage: python3 solve.py [path/to/tweaked]"""
import sys

data = open(sys.argv[1] if len(sys.argv) > 1 else 'tweaked', 'rb').read()
# .rodata: file offset == virtual address in this binary
blob = lambda addr, n: data[addr:addr + n]

# boot() (constructor) XORs the tables with 0x3c (0xc3 if ptrace says a debugger is attached)
dec = lambda addr, n: bytes(b ^ 0x3c for b in blob(addr, n))
SBOX = dec(0x21e0, 256)
K1, K2 = dec(0x21a0, 50), dec(0x2160, 50)
R, TGT = dec(0x2120, 50), dec(0x20e0, 50)

# main(): rol8((SBOX[c] + K1[i]) & 0xff, R[i]) ^ K2[i] == TGT[i]
ror = lambda v, n: ((v >> (n & 7)) | (v << (8 - (n & 7)))) & 0xff
inv = {v: c for c, v in enumerate(SBOX)}
assert len(inv) == 256
flag = bytes(inv[(ror(TGT[i] ^ K2[i], R[i]) - K1[i]) & 0xff] for i in range(50))
print(flag.decode())

# verify_license() is a decoy behind an always-false branch
print('decoy:', bytes(a ^ b for a, b in zip(blob(0x2060, 44), blob(0x20a0, 44))).decode('latin1'))
