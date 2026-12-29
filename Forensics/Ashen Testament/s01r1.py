"""Stage 1 / Phantom Choir: detuned two-tone receiver, pure Python."""
import wave, array, json, math, sys, zlib
base = 'work/s01/r1/'
card = json.load(open(base + 'receiver-card.json'))
def diff(name):
    w = wave.open(base + name); a = array.array('h', w.readframes(w.getnframes()))
    return [a[i] - a[i+1] for i in range(0, len(a), 2)]
p = diff('pilot.wav')
runs, start, last = [], None, None
for i, v in enumerate(p):
    if v:
        if start is None or i - last > 16:
            if start is not None: runs.append((start, last + 1))
            start = i
        last = i
runs.append((start, last + 1))
x = diff('receiver.wav')
print('pilot', len(p), runs, 'receiver', len(x))
scale = (runs[0][1] - runs[0][0]) / card['nominal_pilot_samples'][0]
durs = [round(d * scale) for d in card['nominal_pilot_samples']]
lo = [f / scale for f in card['low_nominal_hz']]
hi = [f / scale for f in card['high_nominal_hz']]
al = card['alphabet']
def power(seg, f):
    c = 2 * math.cos(2 * math.pi * f / 8000); s1 = s2 = 0.0
    for v in seg: s1, s2 = v + c * s1 - s2, s1
    return s1 * s1 + s2 * s2 - c * s1 * s2
def symbol(a, n):
    seg = x[a:a+n]
    l = [power(seg, f) for f in lo]; h = [power(seg, f) for f in hi]
    r, c = max(range(4), key=l.__getitem__), max(range(8), key=h.__getitem__)
    return al[r * 8 + c], (l[r] + h[c]) / n
def decode(start, first, count):
    pos, out, q = start, '', 0
    for k in range(count):
        n = durs[(first + k) % 2]
        ch, s = symbol(pos, n); out += ch; q += s; pos += n
    return out, q
lo_s, hi_s = card['start_interval']
best = max((decode(s, f, 6)[0] == card['sync'], decode(s, f, 6)[1], s, f) for f in (0, 1) for s in range(lo_s, hi_s + 1, 8))
_, _, s0, f = best
s0, f = max(((s, f) for s in range(max(lo_s, s0 - 12), s0 + 13)), key=lambda t: decode(t[0], t[1], 6)[1])
text, _ = decode(s0, f, 61)
print('scale', scale, durs, 'start', s0, 'first', f, text)
msg, check = text[6:54], text[54:]
val = 0
for ch in check: val = val * 32 + al.index(ch)
ok = val == zlib.crc32(msg.encode())
print(msg, 'CRC ok' if ok else 'CRC MISMATCH %x %x' % (val, zlib.crc32(msg.encode())))
open(base + 'answer.txt', 'w').write(msg)
