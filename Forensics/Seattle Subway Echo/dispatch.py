#!/usr/bin/env python3
"""Decode the two-tone dispatch in recovered.wav -> work/dispatch.txt"""
import sys, json, base64, zlib, struct, os
import numpy as np
b = open(sys.argv[1] if len(sys.argv) > 1 else 'recovered.wav', 'rb').read()
ch, i = {}, 12
while i + 8 <= len(b):
    n = int.from_bytes(b[i+4:i+8], 'little')
    ch[b[i:i+4]] = b[i+8:i+8+n]
    i += 8 + n + (n & 1)
cfg = json.loads(ch[b'ecOR'])
N = cfg['block_samples']
x = np.frombuffer(ch[b'data'], '<i2').astype(float)
pairs = []
for k in range(len(x) // N):
    S = np.abs(np.fft.rfft(x[k*N:(k+1)*N]))
    pairs.append((12 + int(S[12:20].argmax()), 32 + int(S[32:40].argmax())))
alpha = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'
table = dict(zip(pairs[:32], alpha))
assert len(table) == 32, 'pilot symbols not unique'
text = ''.join(table[p] for p in pairs[32:])
print('blocks', len(pairs), 'payload symbols', len(text))
print(text)
for trim in range(len(text), 0, -1):
    try:
        raw = base64.b32decode(text[:trim] + '=' * (-trim % 8))
    except Exception:
        continue
    for end in range(len(raw), 0, -1):
        if zlib.crc32(raw[:end]) == cfg['dispatch_crc']:
            os.makedirs('work', exist_ok=True)
            open('work/dispatch.txt', 'wb').write(raw[:end])
            print('dispatch (crc ok):', raw[:end])
            sys.exit(0)
sys.exit('crc not matched')
