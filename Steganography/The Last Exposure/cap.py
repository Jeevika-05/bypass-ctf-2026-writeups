"""Decode the on-screen CAP-ID of every corridor frame by digit-template matching; report deviations from 1000+frame."""
import numpy as np, collections, frames
F, _ = frames.load()
X0, PITCH, Y0, Y1 = 138, 12, 246, 266
def cell(i, p): return (F[i, Y0:Y1, X0 + PITCH * p: X0 + PITCH * (p + 1)] > 110).astype(np.uint8)
def tpl_from_assumption():
    acc = collections.defaultdict(list)
    for i in range(72, 900):
        s = "%04d" % (1000 + i)
        for p in range(4): acc[s[p]].append(cell(i, p))
    t = {}
    for d, cs in acc.items():
        arr = np.stack(cs)
        t[d] = (arr.mean(0) > 0.5).astype(np.uint8)
    return t
T = tpl_from_assumption()
print("digits with templates:", sorted(T))
def decode(i):
    out = ""
    for p in range(4):
        c = cell(i, p)
        out += min(T, key=lambda d: int((T[d] != c).sum()))
    return out
caps = {i: decode(i) for i in range(72, 900)}
np.save("work/caps.npy", np.array([int(caps[i]) for i in range(72, 900)]))
dev = [(i, caps[i]) for i in range(72, 900) if int(caps[i]) != 1000 + i]
print("deviating frames:", len(dev)); print(dev[:80])
print("first/last decoded:", caps[72], caps[899])
