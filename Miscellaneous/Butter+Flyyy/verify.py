import os, sys, itertools, re
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pnglib
base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "work")
N = ["i","am","a","good","boy"]
ims = {n: pnglib.read(f"{base}/handout/{n}.png") for n in N}
full = np.hstack([ims[n] for n in N])
d = np.packbits((full & 1).reshape(-1)).tobytes()
print("size", full.shape, "offset", d.find(b"BYPASS"), "count BYPASS", len(re.findall(rb"BYPASS", d)))
print("first 200:", d[:200])
# which image / bit offset would each single image give
for n in N:
    e = np.packbits((ims[n] & 1).reshape(-1)).tobytes()
    print(n, "offset", e.find(b"BYPASS"), e[:40])
# how long does the structured data at the start last: LSB ones-ratio per row
r = (full & 1).mean(axis=(1,2))
print("row LSB ratio first 5 / overall", r[:5].round(3), r.mean().round(3))
print("orders that decode:")
for p in itertools.permutations(N):
    q = np.packbits((np.hstack([ims[n] for n in p])[300:302] & 1).reshape(-1)).tobytes()
    if q.find(b"BYPASS") >= 0: print("  ", " ".join(p), q[q.find(b'BYPASS'):].split(b"}")[0]+b"}")
o = d.find(b"BYPASS")*8; px = o//3
print("starts at x,y =", px % full.shape[1], px // full.shape[1], "; image seams at", np.cumsum([ims[n].shape[1] for n in N]).tolist())
