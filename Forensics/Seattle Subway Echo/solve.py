#!/usr/bin/env python3
"""Seattle Subway Echo: undo the 2x2 echo mix, recover the token, decrypt the archive."""
import sys, json, struct, hashlib, hmac, zlib
import numpy as np

path = sys.argv[1] if len(sys.argv) > 1 else 'Seattle_Subway_Echo.wav'
b = open(path, 'rb').read()
chunks, i = {}, 12
while i + 8 <= len(b):
    n = int.from_bytes(b[i+4:i+8], 'little')
    chunks[b[i:i+4]] = b[i+8:i+8+n]
    i += 8 + n + (n & 1)
cfg = json.loads(chunks[b'bCFG'])
y_all = np.frombuffer(chunks[b'data'], '<i2').reshape(-1, 2).astype(float)

nibbles = {}
for seg in cfg['capture']['segments']:
    y = y_all[seg['start_frame']:seg['start_frame'] + seg['frames']]
    n = len(y)
    (t0, s0, a0), (t1, s1, a1) = seg['calibration_impulses']
    H = np.zeros((14, 2, 2))                      # H[delay][mic][source]
    for d in range(14):
        H[d, :, s0] = y[t0 + d] / a0
        H[d, :, s1] = y[t1 + d] / a1
    # y = A x, with x[t] unknown for every frame after the calibration responses
    A = np.zeros((2 * n, 2 * n))
    for t in range(n):
        for d in range(min(14, t + 1)):
            A[2*t:2*t+2, 2*(t-d):2*(t-d)+2] = H[d]
    known = np.zeros(2 * n)
    known[2*t0 + s0], known[2*t1 + s1] = a0, a1
    start = t1 + 14
    M = A[:, 2*start:]
    r = y.ravel() - A @ known
    sol, _, rank, _ = np.linalg.lstsq(M, r, rcond=None)
    x = np.zeros((n, 2)); x[start:] = sol.reshape(-1, 2)
    res = np.abs(M @ sol - r).max()
    reads = [x[seg['readout_start'] + k * seg['symbol_stride']] for k in range(seg['symbol_pairs'])]
    err = max(np.abs(v / 70 - np.round(v / 70)).max() for v in reads)
    vals = bytes((int(round(v[0] / 70)) + 8) * 16 + int(round(v[1] / 70)) + 8 for v in reads)
    print('segment', seg['segment'], 'rank', rank, '/', M.shape[1], 'residual %.2g' % res,
          'int err %.2g' % err, vals.hex(), vals)
    nibbles[seg['segment']] = vals
token = b''.join(nibbles[k] for k in sorted(nibbles))
print('token bytes:', token)

arc = cfg['archive']
ct = chunks[cfg['archive_chunk'].encode()]
for name, tok in (('hex', token.hex().encode()), ('raw', token)):
    key = hashlib.sha256(tok).digest()
    stream = b''.join(hmac.new(key, bytes.fromhex(arc['nonce']) + struct.pack('>I', c), hashlib.sha256).digest()
                      for c in range((len(ct) + 31) // 32))
    try:
        out = zlib.decompress(bytes(p ^ q for p, q in zip(ct, stream)))
    except zlib.error as e:
        print(name, 'token failed:', e)
        continue
    print('token used:', tok.decode('latin1'))
    print('sha256 ok:', hashlib.sha256(out).hexdigest() == arc['sha256'], 'bytes', len(out), '/', arc['bytes'])
    open('recovered.wav', 'wb').write(out)
    break
