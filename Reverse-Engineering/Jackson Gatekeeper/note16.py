#!/usr/bin/env python3
"""Note 16: run the damped mechanism backwards from the trusted terminal position."""
import json, collections
d = json.load(open('work/page16.txt', encoding='utf-8'))
o = d['evidence'][0]['json']
imp, rd, T = o['impulses'], o['readings'], len(o['impulses'])
rng = lambda b: range(b[0], b[1] + 1)
found = set()
for div in rng(o['divisors']):
    for fv in rng(o['final_velocity_bounds']):
        x, v = o['final_position'], fv
        X = [0] * (T + 1)
        for t in range(T - 1, -1, -1):
            X[t+1] = x
            x = x - v
            v = v - imp[t] + x // div
        X[0] = x
        if not (o['initial_x_bounds'][0] <= x <= o['initial_x_bounds'][1] and
                o['initial_v_bounds'][0] <= v <= o['initial_v_bounds'][1]):
            continue
        for k in rng(o['clock_shifts']):
            for off in (0, 1):   # position after t updates, or after update number t (0-based)
                if not all(0 <= r['tick'] + k + off <= T for r in rd):
                    continue
                for g in o['gain_options']:
                    bias, n = collections.Counter(r['sensor'] - g * X[r['tick']+k+off] for r in rd).most_common(1)[0]
                    if n >= len(rd) - o['corrupt_count'] and o['bias_bounds'][0] <= bias <= o['bias_bounds'][1]:
                        bad = sorted(r['tick'] for r in rd if r['sensor'] != g * X[r['tick']+k+off] + bias)
                        ans = f'{x},{v},{div},{fv},{k},{g},{bias}|' + ','.join(map(str, bad))
                        found.add(ans)
print('candidates', found)
# k depends on whether tick numbering starts at 0 or 1; the next page's checksum decides
from parse import load
from notebook import open_page
book = load('Jackson_Gatekeeper.bin')[1]['notebook']
for ans in sorted(found):
    try:
        open_page(book, 17, ans)
    except Exception as e:
        print('rejected', ans, type(e).__name__)
        continue
    print(ans)
    open('work/answer16.txt', 'w').write(ans)
