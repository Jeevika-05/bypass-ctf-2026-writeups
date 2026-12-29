import json, wave, numpy as np
d = json.load(open('work/rec/r11_1.json')); card = {e['name']: e for e in d['observations']}['terminal-card.json']['json']
w = wave.open('work/recording.wav'); R = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(float)
env = [np.sqrt((R[k:k + 40] ** 2).mean()) for k in range(0, 2000, 40)]
print([int(e) for e in env])
cands = np.array(card['nominal_frequency_candidates'], float) * 1.0255
n = np.arange(160); E = np.exp(-2j * np.pi * np.outer(cands, n) / 8000) * np.hanning(160)
cls = []
for p in range(0, len(R) - 160, 20):
    a = np.abs(E @ R[p:p + 160]); i = np.argsort(a)[::-1][:2]; cls.append((p + 80, tuple(sorted(i.tolist()))))
runs = []
for pos, c in cls:
    if runs and runs[-1][0] == c: runs[-1][2] = pos
    else: runs.append([c, pos, pos])
print([(r[0], r[1], r[2] - r[1]) for r in runs[:40]])
