import json, wave, sys, zlib
import numpy as np
import base64
obs = {e['name']: e for e in json.load(open(sys.argv[1]))['observations']}
card = obs['receiver-card.json']['json']
for n in ('pilot.wav', 'receiver.wav'): open(n, 'wb').write(base64.b64decode(obs[n]['base64']))
def load(p):
    w = wave.open(p); x = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').reshape(-1, 2).astype(float)
    return x[:, 0] - x[:, 1]
P = load('pilot.wav'); R = load('receiver.wav')
nz = np.nonzero(np.abs(P) > 0)[0]
gaps = np.nonzero(np.diff(nz) > 1)[0]
bursts = []; s = nz[0]
for g in gaps: bursts.append((s, nz[g])); s = nz[g + 1]
bursts.append((s, nz[-1])); print('pilot bursts', bursts)
d = [e - s + 1 for s, e in bursts]; print('durations', d, 'nominal', card['nominal_pilot_samples'])
nom = card['nominal_pilot_samples']; rho = d[0] / nom[0]; print('rho', rho, d[1] / nom[1])
LOW, HIGH = card['low_nominal_hz'], card['high_nominal_hz']
AL = card['alphabet']; SYNC = card['sync']; NP = card['payload_symbols']
def feat(seg, rho):
    n = np.arange(len(seg)); win = np.hanning(len(seg))
    def g(f):
        e = np.exp(-2j * np.pi * (f / rho) * n / 8000); return abs(np.sum(seg * win * e))
    lo = [g(f) for f in LOW]; hi = [g(f) for f in HIGH]
    return int(np.argmax(lo)), int(np.argmax(hi)), min(sorted(lo)[-1] / (sorted(lo)[-2] + 1e-9), sorted(hi)[-1] / (sorted(hi)[-2] + 1e-9))
nzr = np.nonzero(np.abs(R) > 0)[0]; print('receiver first/last nonzero', nzr[0], nzr[-1], len(R))
best = []
for first in (0, 1):
    durs = [nom[first] * rho, nom[1 - first] * rho]
    for start in range(0, 1001):
        pos = float(start); out = []; conf = []
        for k in range(len(SYNC)):
            L = durs[k % 2]; a = int(pos + L * 0.15); b = int(pos + L * 0.85)
            lo, hi, c = feat(R[a:b], rho); out.append(AL[lo * 8 + hi]); conf.append(c); pos += L
        if ''.join(out) == SYNC: best.append((first, start))
print('sync matches', best)
for first, start in best:
    durs = [nom[first] * rho, nom[1 - first] * rho]; pos = float(start); out = []
    for k in range(len(SYNC) + NP + 7):
        L = durs[k % 2]; a = int(pos + L * 0.15); b = int(pos + L * 0.85)
        lo, hi, c = feat(R[a:b], rho); out.append(AL[lo * 8 + hi]); pos += L
    s = ''.join(out); msg = s[6:6 + NP]; tail = s[6 + NP:]
    A32 = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'
    for name, alph in (('std', A32), ('card', AL)):
        try: v = 0; [v := v * 32 + alph.index(ch) for ch in tail]
        except ValueError: continue
        print(first, start, msg, tail, name, hex(v), hex(zlib.crc32(msg.encode())))

