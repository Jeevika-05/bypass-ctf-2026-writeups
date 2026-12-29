import json, base64, io, wave, sys
import numpy as np
obs = {e['name']: e for e in json.load(open('work/rec/r5_0.json'))['observations']}
for n in ('pilot.wav', 'receiver.wav'):
    raw = base64.b64decode(obs[n]['base64']); open('work/' + n, 'wb').write(raw)
    w = wave.open(io.BytesIO(raw)); print(n, w.getparams())
w = wave.open('work/pilot.wav')
x = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').reshape(-1, 2).astype(float)
D = x[:, 0] - x[:, 1]; S = x[:, 0] + x[:, 1]
env = lambda s: [int(np.sqrt((s[k:k + 80] ** 2).mean())) for k in range(0, len(s), 80)]
print('D', env(D)); print('S', env(S))
