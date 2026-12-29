import json, wave, sys, zlib
import numpy as np
exec(open('solvers/f_spectrum.py').read().split("inv = {v: k")[0])   # reuse: loads card, T, R, book, s, AL, SYM
AL = card['alphabet']; sync = card['sync']; NP = card['payload_symbols']
fl = {c: (book[c][0] * s, book[c][1] * s) for c in AL}
def classify2(seg):
    n = np.arange(len(seg)); w = np.hanning(len(seg))
    def g(f): return abs(np.sum(seg * w * np.exp(-2j * np.pi * f * n / 8000)))
    cache = {}
    best = max(AL, key=lambda c: (cache.setdefault(fl[c][0], g(fl[c][0])) + cache.setdefault(fl[c][1], g(fl[c][1]))))
    return best
def b32(tail):
    v = 0
    for c in tail: v = v * 32 + AL.index(c)
    return v
for delta in [91, 78, 65, 52]:
    for first in (0, 1):
        for start in range(270, 311):
            pos = start; out = []; okk = True
            for k in range(6):
                dur = SYM + (delta if (k + first) % 2 else 0); a = pos + int(dur * .2); b = pos + int(dur * .8)
                if b > len(R): okk = False; break
                c = classify2(R[a:b])
                if c != sync[k]: okk = False; break
                pos += dur
            if not okk: continue
            for st in range(max(0, start - 2), start + 3):
                pos = st; out = []
                for k in range(6 + NP + 7):
                    dur = SYM + (delta if (k + first) % 2 else 0); a = pos + int(dur * .2); b = pos + int(dur * .8)
                    out.append(classify2(R[a:b]) if b <= len(R) else '?'); pos += dur
                s_ = ''.join(out); msg = s_[6:6 + NP]; tail = s_[6 + NP:]
                if '?' not in s_ and zlib.crc32(msg.encode()) == b32(tail):
                    print('FOUND', delta, first, st, msg, tail)
                    ans = msg + '|' + ','.join(f'{book[c][0]}/{book[c][1]}' for c in AL); print(ans); open(sys.argv[1], 'w').write(ans); raise SystemExit
print('none')
