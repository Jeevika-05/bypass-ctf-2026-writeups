#!/usr/bin/env python3
import struct, json, sys, math, hashlib, hmac, zlib
import numpy as np
W = sys.argv[1] if len(sys.argv) > 1 else 'Firefly_Radio_Silence.wav'
OUT = sys.argv[2] if len(sys.argv) > 2 else 'work/recovered.wav'
d = open(W, 'rb').read(); i = 12; ch = {}
while i < len(d):
    cid = d[i:i + 4]; sz = struct.unpack('<I', d[i + 4:i + 8])[0]; ch[cid] = d[i + 8:i + 8 + sz]; i += 8 + sz + (sz & 1)
cfg = json.loads(ch[b'bCFG']); sig = cfg['signal']
x = np.frombuffer(ch[b'data'], dtype='<i2').reshape(-1, 2).astype(float)
cal = np.array(sig['calibration'], float)               # pre-mix [source, interference]
obs = x[:len(cal)]
# obs = cal @ M.T  -> solve M
Mt, *_ = np.linalg.lstsq(cal, obs, rcond=None); M = Mt.T
print('M est', M.round(3).tolist())
Mi = np.round(M)
print('M int', Mi.tolist(), 'resid', np.abs(obs - cal @ Mi.T).max())
rec = x @ np.linalg.inv(Mi).T
print('cal residual of unmix', np.abs(rec[:len(cal)] - cal).max())
src = rec[:, 0]
def tmpl(mode, k, n):
    t = np.arange(n) / n; chip = np.floor(16 * t).astype(int)
    if mode == 'FSK': v = np.sin(2 * np.pi * (k + 2) * t)
    elif mode == 'QAM': v = ((2 * (k // 4) - 3) * np.sin(10 * np.pi * t) + (2 * (k % 4) - 3) * np.cos(10 * np.pi * t)) / 6
    elif mode == 'WALSH': v = 1 - 2 * np.array([bin(k & c).count('1') & 1 for c in chip])
    elif mode == 'PPM': v = (chip == k).astype(float)
    elif mode == 'MULTI': v = sum((1 if (k >> j) & 1 else -1) * np.sin(2 * np.pi * (j + 3) * t) for j in range(4)) / 4
    elif mode == 'PWM': v = np.where(chip <= k, 1.0, -1.0)
    elif mode == 'PSK': v = np.sin(12 * np.pi * t + 2 * np.pi * k / 16)
    elif mode == 'CHIRP': v = np.sin(2 * np.pi * (3 * t + (k + 1) * t * t / 2))
    return 1600 * v
data = b''
for b in sig['bursts']:
    a0, a1 = b['frames']; n = b['symbol_frames']; assert (a1 - a0) == 16 * n
    T = [tmpl(b['mode'], k, n) for k in range(16)]
    det = []
    for s in range(16):
        seg = src[a0 + s * n:a0 + (s + 1) * n]
        err = [np.sum((seg - t) ** 2) for t in T]
        det.append(int(np.argmin(err)))
    tr = b['training']
    fits = [(a, bb) for a in range(1, 16, 2) for bb in range(16) if all((a * det[i] + bb) % 16 == tr[i] for i in range(4))]
    if len(fits) != 1: print('burst', b['number'], 'det', det, 'fits', fits)
    a, bb = fits[0]
    nib = [(a * k + bb) % 16 for k in det[4:]]
    byt = bytes((nib[2 * i] << 4) | nib[2 * i + 1] for i in range(6))
    print(b['number'], b['mode'], det, (a, bb), byt.hex()); data += byt
token = data.hex(); print('TOKEN', token)
key = hashlib.sha256(token.encode()).digest(); ar = sig and cfg['archive']
ct = ch[b'bDAT']; nonce = bytes.fromhex(ar['nonce']); ks = b''; c = 0
while len(ks) < len(ct):
    ks += hmac.new(key, nonce + struct.pack('>I', c), hashlib.sha256).digest(); c += 1
pt = zlib.decompress(bytes(p ^ q for p, q in zip(ct, ks)))
print(len(pt), ar['bytes'], hashlib.sha256(pt).hexdigest() == ar['sha256'])
open(OUT, 'wb').write(pt)
