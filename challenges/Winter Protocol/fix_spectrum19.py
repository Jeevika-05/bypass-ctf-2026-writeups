import json, wave, io, numpy as np, zlib, collections
import wauto

rec = json.loads(open('r19.json', 'rb').read())
j = rec['cases'][0]
assert j['record'] == 'Spectrum Card'
files = wauto.fc_build_data(j['observations'])


def rd(b):
    w = wave.open(io.BytesIO(b))
    return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float), w.getframerate()


card = files['terminal-card.json']
tr, fs = rd(files['training.wav'])
rec_, _ = rd(files['recording.wav'])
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
        seg = rec_[pos:pos + dur]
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
msgs = collections.Counter(msg for ok, cc, msg, crc in oks)
print("top msg modes:", msgs.most_common(5))
final_msg = msgs.most_common(1)[0][0]
ans = final_msg + '|' + ','.join('%d/%d' % p for p in codebook)
print("ANSWER:", ans)

import hashlib
expected = files['terminal-card.json'].get('answer_sha256')
print('expected sha field present:', expected)

# patch a19.json: keep case 1's already-solved answer, replace case 0's
a19 = json.load(open('a19.json'))
a19[0] = ans
json.dump(a19, open('a19.json', 'w'))
print("wrote a19.json:", a19)
