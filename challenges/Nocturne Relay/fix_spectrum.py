import sys, json, base64, wave, io, numpy as np, zlib

sys.path.insert(0, '.')
import auto2

previous = auto2.load_previous(33)
tasks = auto2.get_tasks(33, previous)
j = tasks[1]
assert j['record'] == 'Spectrum Card'
files = auto2.fc_build_data(j['observations'])


def rd(b):
    w = wave.open(io.BytesIO(b))
    return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float), w.getframerate()


card = files['terminal-card.json']
tr, fs = rd(files['training.wav'])
rec, _ = rd(files['recording.wav'])
sym = card['training_symbols']
alpha = card['alphabet']
cands = card['nominal_frequency_candidates']
N = len(tr) // 32
scale = N / card['nominal_training_samples']
afreq = [c / scale for c in cands]
basis = {}


def energies(seg, trim=0.1):
    k = int(len(seg) * trim)
    seg = seg[k:len(seg) - k]
    n = len(seg)
    if n not in basis:
        t = np.arange(n) / fs
        w = np.hanning(n)
        basis[n] = np.exp(-2j * np.pi * np.outer(afreq, t)) * w
    return np.abs(basis[n] @ seg)


def top2(seg):
    e = energies(seg)
    i = np.argsort(-e)[:2]
    return tuple(sorted(int(x) for x in i)), e


book = {}
for k, s in enumerate(sym):
    pair, e = top2(tr[k * N:(k + 1) * N])
    book[pair] = s
inv = {s: p for p, s in book.items()}
codebook = [(cands[inv[a][0]], cands[inv[a][1]]) for a in alpha]
short = N
sync = card['sync']
npay = card['payload_symbols']
total = len(sync) + npay + 7


def decode(delta, first_long, start, count):
    pos = start
    out = []
    for k in range(count):
        dur = short + delta * ((k + first_long) % 2)
        seg = rec[pos:pos + dur]
        pos += dur
        if len(seg) < dur:
            out.append('?')
            continue
        pair, e = top2(seg)
        out.append(book.get(pair, '?'))
    return ''.join(out)


cands_ = []
for delta in card['actual_duration_delta_candidates']:
    for first_long in (0, 1):
        for start in range(0, card['start_interval'][1] + 1):
            if decode(delta, first_long, start, len(sync)) == sync:
                cands_.append((delta, first_long, start))
print("sync candidates", len(cands_))

good = []
for c in cands_:
    s_ = decode(*c, total)
    msg = s_[len(sync):len(sync) + npay]
    crcd = s_[len(sync) + npay:]
    if '?' in msg or '?' in crcd:
        continue
    crc = 0
    for ch in crcd:
        crc = crc * 32 + alpha.index(ch)
    ok = zlib.crc32(msg.encode()) == crc
    good.append((ok, c, msg, crc))

oks = [g for g in good if g[0]]
print("num crc-valid candidates:", len(oks), "of", len(good))

import collections
L = len(oks[0][2])
cons = []
for i in range(L):
    c = collections.Counter(msg[i] for ok, cc, msg, crc in oks)
    cons.append(c.most_common(1)[0])
consensus = ''.join(c[0] for c in cons)
print("consensus:", consensus)
print("per-pos agreement:", [c[1] for c in cons])
print("fraction candidates matching consensus exactly:", sum(1 for ok, cc, msg, crc in oks if msg == consensus), "/", len(oks))

msgs = collections.Counter(msg for ok, cc, msg, crc in oks)
print("top msg modes:", msgs.most_common(5))

final_msg = msgs.most_common(1)[0][0]
ans = final_msg + '|' + ','.join('%d/%d' % p for p in codebook)
print("ANSWER:", ans)
open('rec/a33_1.txt', 'w', newline='').write(ans)
