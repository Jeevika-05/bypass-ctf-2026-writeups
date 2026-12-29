import json, sys, zlib
import numpy as np
d = json.load(open('work/rec/r7_0.json')); ev = {e['name']: e for e in d['observations']}
rc = ev['receiver.json']['json']
x = np.frombuffer(open('work/capture.i16', 'rb').read(), dtype='<i2').astype(float) if False else np.frombuffer(open('work/capture.i16', 'rb').read(), dtype='<i2').astype(float)
cs = np.concatenate([[0], np.cumsum(x)])
codes = [np.array(c, float) for c in rc['chip_candidates']]
sync = [int(b) for b in rc['sync']]; sgn = np.array([1 if b else -1 for b in sync], float)
BASE, P = 3, 19   # from pilot: runs of 3 with a 4 every 19 chips
NB = 16 + 72 * 7
def chips(start, nchips):
    c = np.arange(nchips); st = start + BASE * c + c // P; ln = BASE + ((c + 1) % P == 0)
    if st[-1] + ln[-1] > len(x): return None
    return (cs[st + ln] - cs[st]) / ln
def bit_stats(start, code, nbits):
    ch = chips(start, nbits * 31)
    return None if ch is None else ch.reshape(nbits, 31) @ code
res = []
for start in range(0, 512):
    for ci, code in enumerate(codes):
        s = bit_stats(start, code, 16)
        if s is None: continue
        res.append((abs(float(s @ sgn)), start, ci, 1 if s @ sgn > 0 else -1))
res.sort(reverse=True); print(res[:8])
def hamming_decode(cw):
    b = [0] + list(cw); s = (b[1] ^ b[3] ^ b[5] ^ b[7]) + 2 * (b[2] ^ b[3] ^ b[6] ^ b[7]) + 4 * (b[4] ^ b[5] ^ b[6] ^ b[7])
    if s: b[s] ^= 1
    return (b[3] << 3) | (b[5] << 2) | (b[6] << 1) | b[7]
def decode_frame(start, ci, pol):
    s = bit_stats(start, codes[ci], NB)
    if s is None: return None
    bits = (s * pol > 0).astype(int)[16:]
    mat = bits.reshape(7, 72)  # column-major interleave: stream[col*72+row]
    nib = [hamming_decode(mat[:, r]) for r in range(72)]
    by = bytes((nib[i] << 4) | nib[i + 1] for i in range(0, 72, 2))
    return by
seen = []
for stat, start, ci, pol in res[:200]:
    if any(abs(start - s2) < 40 or ci == c2 for s2, c2 in seen): continue
    seen.append((start, ci)); by = decode_frame(start, ci, pol)
    if by is None: continue
    ok = zlib.crc32(by[:32]) == int.from_bytes(by[32:], 'big')
    print('frame', start, ci, pol, round(stat), by[:32], 'crc ok' if ok else 'crc bad')
    if ok: open(sys.argv[1], 'w').write(by[:32].decode())
    if len(seen) >= 4: break
