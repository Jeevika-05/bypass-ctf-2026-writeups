"""Stage 7: Mutual Preference (brute force) and Spectrum Card (tone codebook demodulation)."""
import json, itertools, wave, array, math, zlib
q = json.load(open('work/s07/r1/preferences.json'))
L, R, C = q['left_preferences'], q['right_preferences'], q['costs']
lr = [{v: i for i, v in enumerate(x)} for x in L]; rr = [{v: i for i, v in enumerate(x)} for x in R]
best = None
for p in itertools.permutations(range(9)):
    cost = sum(C[i][p[i]] for i in range(9))
    if best and (cost, p) >= best: continue
    inv = [0]*9
    for i, j in enumerate(p): inv[j] = i
    if all(not (rr[j][i] < rr[j][inv[j]]) for i in range(9) for j in L[i][:lr[i][p[i]]]):
        best = (cost, p)
a1 = f"{best[0]}|{','.join(map(str, best[1]))}"
print(a1)

base = 'work/s07/r2/'
card = json.load(open(base + 'terminal-card.json'))
def load(f):
    w = wave.open(base + f); return array.array('h', w.readframes(w.getnframes()))
tr, x = load('training.wav'), load('recording.wav')
n0 = len(tr) // len(card['training_symbols']); s = n0 / card['nominal_training_samples']
noms = card['nominal_frequency_candidates']; freqs = [f / s for f in noms]
coef = [2*math.cos(2*math.pi*f/8000) for f in freqs]
def power(seg, c):
    s1 = s2 = 0.0
    for v in seg: s1, s2 = v + c*s1 - s2, s1
    return s1*s1 + s2*s2 - c*s1*s2
def tones(sig, a, n):
    seg = sig[a:a+n]; pw = [power(seg, c) for c in coef]
    top = sorted(range(len(pw)), key=pw.__getitem__, reverse=True)
    return tuple(sorted((noms[top[0]], noms[top[1]]))), (pw[top[0]] + pw[top[1]]) / n
book = {ch: tones(tr, i*n0, n0)[0] for i, ch in enumerate(card['training_symbols'])}
rev = {v: k for k, v in book.items()}
print('scale', s, 'n0', n0, 'distinct pairs', len(rev), len(x))
al = card['alphabet']
def decode(start, durs, count):
    pos, out, qual = start, '', 0.0
    for k in range(count):
        n = durs[k % 2]; t, e = tones(x, pos, n); out += rev.get(t, '?'); qual += e; pos += n
    return out, qual
lo, hi = card['start_interval']
opts = set()
for d in card['actual_duration_delta_candidates']:
    for short in (n0, n0 - d, n0 - d//2):
        opts |= {(short, short + d), (short + d, short)}
cands = []
for durs in opts:
    for st in range(lo, hi + 1, 24):
        out, qual = decode(st, durs, 6)
        cands.append((sum(a == b for a, b in zip(out, card['sync'])), qual, st, durs))
cands.sort(reverse=True)
results = []
for m, qual, st, durs in cands[:25]:
    for st2 in range(max(0, st - 24), st + 25, 4):
        out, qu = decode(st2, durs, 6)
        if out == card['sync']: results.append((qu, st2, durs))
results.sort(reverse=True)
tried = set()
for qu, st, durs in results:
    if len(tried) > 30: break
    tried.add((st, durs))
    out, _ = decode(st, durs, 6 + 64 + 7)
    msg, chk = out[6:70], out[70:]
    if '?' in out: continue
    v = 0
    for ch in chk: v = v*32 + al.index(ch)
    if v == zlib.crc32(msg.encode()):
        print('start', st, 'durations', durs, 'CRC ok', msg)
        a2 = msg + '|' + ','.join(f'{book[c][0]}/{book[c][1]}' for c in al)
        open('work/s07/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
        break
else:
    print('no CRC match; best', cands[:5], results[:5])
