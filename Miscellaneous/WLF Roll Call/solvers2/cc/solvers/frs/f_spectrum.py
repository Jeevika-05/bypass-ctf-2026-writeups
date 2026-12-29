import json, wave, sys, zlib, itertools
import numpy as np
d = json.load(open('work/rec/r11_1.json')); card = {e['name']: e for e in d['observations']}['terminal-card.json']['json']
def load(p):
    w = wave.open(p); return np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(float)
T = load('work/training.wav'); R = load('work/recording.wav')
AL = card['alphabet']; cands = np.array(card['nominal_frequency_candidates'], float)
SYM = 624
def peaks(seg, k=2):
    n = 8192; f = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n)); fr = np.fft.rfftfreq(n, 1 / 8000)
    out = []
    for i in np.argsort(f)[::-1]:
        if all(abs(fr[i] - q) > 60 for q in out): out.append(fr[i])
        if len(out) == k: break
    return sorted(out)
meas = {}
for i, ch in enumerate(card['training_symbols']):
    meas[ch] = peaks(T[i * SYM + 40:(i + 1) * SYM - 40])
allf = np.array([f for v in meas.values() for f in v])
# estimate common scale s: measured = nominal * s
best = min(((np.sum(np.min(np.abs(allf[:, None] - cands[None, :] * s), axis=1)), s) for s in np.arange(0.9, 1.15, 0.0005)))
print('scale', best)
s = best[1]
book = {}
for ch, v in meas.items():
    book[ch] = tuple(int(cands[np.argmin(abs(cands * s - f))]) for f in v)
print(book); assert len(set(book.values())) == 32 and all(a != b for a, b in book.values()), 'codebook not injective'
inv = {v: k for k, v in book.items()}
lows = sorted({c for c in cands}); 
def classify(seg):
    f = peaks(seg)
    return inv.get(tuple(int(cands[np.argmin(abs(cands * s - x))]) for x in f))
sync = card['sync']; NP = card['payload_symbols']
def b32(tail):
    v = 0
    for c in tail: v = v * 32 + AL.index(c)
    return v
res = []
for delta in card['actual_duration_delta_candidates']:
    for first in (0, 1):
        for start in range(0, 601, 1):
            pos = start; out = []; ok = True
            for k in range(6):
                dur = SYM + (delta if (k + first) % 2 else 0); a = pos + int(dur * .15); b = pos + int(dur * .85)
                if b > len(R): ok = False; break
                c = classify(R[a:b])
                if c != sync[k]: ok = False; break
                out.append(c); pos += dur
            if ok: res.append((delta, first, start))
print('sync alignments', len(res), res[:5], res[-3:])
for delta, first, start in [r for r in res if r[0] == 91 and r[2] in range(285, 298)][:30]:
    pos = start; out = []
    for k in range(6 + NP + 7):
        dur = SYM + (delta if (k + first) % 2 else 0); a = pos + int(dur * .15); b = pos + int(dur * .85)
        c = classify(R[a:b]) if b <= len(R) else None; out.append(c or '?'); pos += dur
    s_ = ''.join(out); msg = s_[6:6 + NP]; tail = s_[6 + NP:]
    if '?' in s_: continue
    if zlib.crc32(msg.encode()) == b32(tail) & 0xffffffff or zlib.crc32(msg.encode()) == b32(tail):
        print('FOUND', delta, first, start, msg, tail)
        ans = msg + '|' + ','.join(f'{book[c][0]}/{book[c][1]}' for c in AL); print(ans); open(sys.argv[1], 'w').write(ans); break
else: print('no crc match; sample', s_)
