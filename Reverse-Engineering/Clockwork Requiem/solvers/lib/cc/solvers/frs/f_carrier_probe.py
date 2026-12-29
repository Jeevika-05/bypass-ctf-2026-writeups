import json, base64, sys
import numpy as np
d = json.load(open('work/rec/r7_0.json'))
ev = {e['name']: e for e in d['observations']}
rc = ev['receiver.json']['json']; print(json.dumps({k: v for k, v in rc.items() if k != 'chip_candidates'}))
print('chip candidates', len(rc['chip_candidates']), [''.join(map(str, c)) if isinstance(c, list) else c for c in rc['chip_candidates']][:3])
print(rc['chip_candidates'][0])
for n in ('capture.i16', 'pilot.i16'):
    raw = base64.b64decode(ev[n]['base64']); open('work/' + n, 'wb').write(raw)
    x = np.frombuffer(raw, dtype='<i2'); print(n, len(x), x[:40].tolist())
p = np.frombuffer(open('work/pilot.i16', 'rb').read(), dtype='<i2')
# run lengths of sign changes in pilot
sg = np.sign(p); runs = []; c = 1
for a, b in zip(sg[:-1], sg[1:]):
    if a == b: c += 1
    else: runs.append(c); c = 1
runs.append(c); print('pilot runs', runs[:80], len(runs))
