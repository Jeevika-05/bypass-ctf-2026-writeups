import json, sys, hashlib
import numpy as np
j = json.load(open(sys.argv[1]))['observations'][0]['json']; AL = j['alphabet']
pil = np.array(j['pilot'], float); rec = np.array(j['recording'], float)
print(len(pil), len(rec), pil[:8], pil.std())
def score(sig, M, c, n_samp):
    n = np.arange(n_samp); out = []
    for s in range(-16, 17):
        ph = 2 * np.pi * (14 * n / M + c * s * n * n / (M * M))
        z = np.sum(sig * np.exp(-1j * ph)); out.append(abs(z) / (np.linalg.norm(sig) * np.sqrt(n_samp / 2) + 1e-9))
    return np.array(out)
best = None
for M in (80, 97, 96, 64, 128):
    for c in (0.5, 1.0, 0.25, 2.0):
        tot = 0; slopes = []
        for k in range(32):
            seg = pil[k * 97:(k + 1) * 97]; sc = score(seg, M, c, 97); tot += sc.max(); slopes.append(int(sc.argmax()) - 16)
        distinct = len(set(slopes))
        print(M, c, round(tot / 32, 3), 'distinct', distinct)
        if best is None or (distinct, tot) > best[:2]: best = (distinct, tot, M, c, slopes)
print(best)
distinct, tot, M, c, slopes = best
mp = {s: AL[k] for k, s in enumerate(slopes)}
msg = []
for k in range(len(rec) // 97):
    sc = score(rec[k * 97:(k + 1) * 97], M, c, 97); msg.append(mp.get(int(sc.argmax()) - 16, '?'))
m = ''.join(msg); print(m, hashlib.sha256(m.encode()).hexdigest() == j['answer_sha256'])
if hashlib.sha256(m.encode()).hexdigest() == j['answer_sha256']: open(sys.argv[2], 'w').write(m)
