#!/usr/bin/env python3
"""Note 18: brute-force the radius-one rule and export rotation, then rewind the reversible automaton."""
import json
from parse import load
from notebook import open_page
d = json.load(open('work/page18.txt', encoding='utf-8'))
o = d['evidence'][0]['json']
W = o['width']; M = (1 << W) - 1
def rotr(x, k): k %= W; return ((x >> k) | (x << (W - k))) & M
def F(rule, x):
    l = ((x << 1) | (x >> (W - 1))) & M     # bit i holds x[i-1]
    r = ((x >> 1) | (x << (W - 1))) & M     # bit i holds x[i+1]
    out = 0
    for n in range(8):
        if rule >> n & 1:
            out |= (l if n & 4 else ~l) & (x if n & 2 else ~x) & (r if n & 1 else ~r) & M
    return out
sols = []
for rule in range(256):
    k = None
    for c in o['calibration']:
        a, b = c['initial']
        for _ in range(c['steps']): a, b = b, a ^ F(rule, b)
        ea, eb = c['exported']
        fit = {s for s in range(W) if rotr(a, s) == ea and rotr(b, s) == eb}   # list rotate-left = integer rotate-right
        k = fit if k is None else k & fit
        if not k: break
    sols += [(rule, s) for s in k]
print('solutions', sols)
book = load('Jackson_Gatekeeper.bin')[1]['notebook']
for rule, s in sols:
    for shift in (s, (W - s) % W):     # either reading of "rotated left"; the next page's checksum decides
        a, b = (rotr(x, -s) for x in o['exported_terminal'])
        for _ in range(o['main_steps']): a, b = b ^ F(rule, a), a
        ans = f'{rule},{shift},{a},{b}'
        try:
            open_page(book, 19, ans)
        except Exception as e:
            print('rejected', ans, type(e).__name__); continue
        print(ans)
        open('work/answer18.txt', 'w').write(ans)
