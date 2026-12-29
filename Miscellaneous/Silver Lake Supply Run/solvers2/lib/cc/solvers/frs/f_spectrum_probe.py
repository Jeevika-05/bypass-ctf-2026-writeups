import json, base64, wave, io
import numpy as np
d = json.load(open('work/rec/r11_1.json')); ev = {e['name']: e for e in d['observations']}
card = ev['terminal-card.json']['json']; print(json.dumps(card))
for n in ('training.wav', 'recording.wav'):
    raw = base64.b64decode(ev[n]['json']) if isinstance(ev[n].get('json'), str) else base64.b64decode(ev[n]['base64'])
    open('work/' + n, 'wb').write(raw); w = wave.open(io.BytesIO(raw)); print(n, w.getparams())
