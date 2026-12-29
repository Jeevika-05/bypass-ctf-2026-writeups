"""RMS / L-R statistics of the recording in blocks. usage: look.py WAV"""
import sys, struct, numpy as np
d = open(sys.argv[1], "rb").read()
i = d.find(b"data", 36 + 1029)
x = np.frombuffer(d, dtype="<i2", offset=i + 8).reshape(-1, 2).astype(float)
print("frames", len(x), "symbols of 96:", len(x) / 96, "after offset", len(x) - 3292800)
step = 3292800 // 16
for s in range(0, len(x), step):
    b = x[s:s + step]
    l, r = b[:, 0], b[:, 1]
    print(f"{s:8d} n={len(b):7d} rmsL={l.std():8.1f} rmsR={r.std():8.1f} corr={np.corrcoef(l, r)[0,1]:+.3f} peak={np.abs(b).max():.0f}")
