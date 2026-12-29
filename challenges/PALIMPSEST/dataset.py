#!/usr/bin/env python3
"""Training presses: the 21 calibration presses, plus the words reconstructed uniquely (first solution)."""
import json

M = json.load(open('work/pal/machine.json'))
ENG = [set(e) for e in M['engage']]
PAR = M['linkage']['parent']
CH = {int(k): v for k, v in M['linkage']['children'].items()}


def short():
    out = []
    for r in json.load(open('work/pal/short_records.json'))['records']:
        w = r['start_windows']
        pts = r['plaintext']
        for t, nw in enumerate(r['windows_after_each_press']):
            d = [((b - a + 13) % 26) - 13 for a, b in zip(w, nw)]
            out.append((r['id'], w, d, ord(pts[t]) - 65))
            w = nw
    return out


def reconstructed():
    out = []
    for r in json.load(open('recon_MAXNEG1.json')):
        if 1 <= r['nsols'] <= 2:
            s = r['sols'][0]
            for t, d in enumerate(s['deltas']):
                out.append(('%s.%d' % (r['id'], r['pos']), s['wins'][t], d, r['pts'][t]))
    return out
