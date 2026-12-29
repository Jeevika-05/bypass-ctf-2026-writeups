"""Print the per-press moves of the sample words that solved uniquely (walkrec.json)."""
import json
from solve import ENG, D, PAR, CH
from walkrec import words
msgs = {m['id']: m for m in json.load(open(D+'samples.json'))['messages']}
for k, v in json.load(open('walkrec.json')).items():
    if not v: continue
    mid, i = k.split('.')
    _, win, pt, ct, end = list(words(msgs[mid]))[int(i)]
    print(k)
    win = list(win)
    for t, (seed, sq) in enumerate(v[0]):
        desc = ' '.join(f"{w}{'+' if s>0 else '-'}{'E' if (win[w]+s)%26 in ENG[w] else '.'}" for w, s in sq)
        print('  ', t, desc, ' | old', win)
        for w, s in sq: win[w] = (win[w]+s) % 26
