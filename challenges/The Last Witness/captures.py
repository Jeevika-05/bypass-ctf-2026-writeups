#!/usr/bin/env python3
"""Decode scope-*.vcd: I2C (matrix key) and 9-bit UART frames. Usage: python3 captures.py"""
import bisect, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work', 'x') + os.sep

def load(f):
    t = 0; ev = {'a': [], 'b': [], 'c': []}
    for l in open(D + f):
        l = l.strip()
        if l.startswith('#'): t = int(l[1:])
        elif len(l) == 2 and l[1] in ev:
            v = int(l[0])
            if not ev[l[1]] or ev[l[1]][-1][1] != v: ev[l[1]].append((t, v))
    return ev

def at(sig, t):
    return sig[bisect.bisect_right(sig, (t, 2)) - 1][1]

def crc16(data):
    c = 0xFFFF
    for b in data:
        c ^= b << 8
        for _ in range(8): c = ((c << 1) ^ (0x1021 if c & 0x8000 else 0)) & 0xFFFF
    return c

def uart(sig, nominal):
    """9-bit UART decoder. The recorder's clock wanders, so the bit period is
    re-measured from the edges inside every byte."""
    out = []; i = 0; bit = nominal
    while i < len(sig):
        t, v = sig[i]; i += 1
        if v != 0: continue
        num = den = 0; j = i; local = bit
        while j < len(sig):
            x = sig[j][0] - t; n = round(x / local)
            if n > 10 or x > 10.5 * local: break
            if n:
                num += x * n; den += n * n; local = num / den
            j += 1
        if den > 8: bit = local
        bits = [at(sig, t + int(local * (n + 1.5))) for n in range(10)]
        out.append((t, sum(b << n for n, b in enumerate(bits[:8])), bits[8], bits[9]))
        while i < len(sig) and sig[i][0] < t + local * 10.5: i += 1
    return out

def i2c(scl, sda):
    evs = sorted([(t, 0, v) for t, v in scl[1:]] + [(t, 1, v) for t, v in sda[1:]])
    c, d = scl[0][1], sda[0][1]; out = []; bits = []; active = False
    for t, w, v in evs:
        if w == 0:
            c = v
            if v and active:
                bits.append(d)
                if len(bits) == 9:
                    out.append(int(''.join(map(str, bits[:8])), 2)); out.append('a%d' % bits[8]); bits = []
        else:
            d = v
            if c:
                out.append('S' if v == 0 else 'P'); bits = []; active = v == 0
    return out

def fit_bit(d):
    """measured bit period: least squares over the short edge intervals"""
    # seed from the typical single-bit interval, not the nominal crystal baud rate
    one = sorted(x for x in d if x < 1.5 * min(d))
    bit = one[len(one) // 2]
    for _ in range(8):
        pairs = [(x, round(x / bit)) for x in d if x < 8.5 * bit]
        bit = sum(x * n for x, n in pairs) / sum(n * n for _, n in pairs)
    return bit

def decode():
    res = {}
    for f in ('scope-1.vcd', 'scope-2.vcd'):
        ev = load(f)
        # idle level of every line is high: a probe that starts low is inverted
        ev = {k: [(t, v ^ (s[0][1] == 0)) for t, v in s] for k, s in ev.items()}
        tx = max(ev, key=lambda k: len(ev[k]))
        rest = sorted((k for k in ev if k != tx), key=lambda k: -len(ev[k]))
        scl, sda = rest
        d = [b[0] - a[0] for a, b in zip(ev[tx], ev[tx][1:])]
        bit = fit_bit(d)
        trace = i2c(ev[scl], ev[sda])
        by = uart(ev[tx], bit)
        frames = []
        for n, (t, v, b9, stop) in enumerate(by):
            if b9 and v == 0xB7:
                body = by[n + 1:n + 16]
                if len(body) == 15:
                    p = bytes(x[1] for x in body)
                    ok = crc16(p[:13]) == p[13] | p[14] << 8 and all(x[3] for x in body) and not any(x[2] for x in body)
                    frames.append((p, ok))
        res[f] = (trace, by, frames, bit, tx, scl, sda)
    return res

if __name__ == '__main__':
    for f, (trace, by, frames, bit, tx, scl, sda) in decode().items():
        print(f, 'tx', tx, 'scl', scl, 'sda', sda, 'bit %.0f' % bit, 'bytes', len(by), 'frames', len(frames), 'good', sum(ok for _, ok in frames))
        print(' i2c:', ' '.join(x if isinstance(x, str) else '%02X' % x for x in trace))
        for p, ok in frames[:6]: print(' ', p.hex(' '), ok)
        print(' bad:', [(i, p.hex()) for i, (p, ok) in enumerate(frames) if not ok])
        seen = [p[1] for p, ok in frames[2:] if ok]
        print(' types', sorted({p[0] for p, ok in frames if ok}), 'missing idx', sorted(set(range(128)) - set(seen)), 'dups', len(seen) - len(set(seen)))
