import os, sys, itertools, re
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pnglib
base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "work")
ims = {n: pnglib.read(f"{base}/handout/{n}.png") for n in ["i","am","a","good","boy"]}
full = np.hstack([ims[n] for n in ["i","am","a","good","boy"]])
np.save(f"{base}/full.npy", full)
pnglib.write(f"{base}/stitched.png", full)
for bit in range(3):
    for c, nm in enumerate("RGB"):
        pnglib.write(f"{base}/{nm}{bit}.png", ((full[..., c] >> bit) & 1) * 255)
    pnglib.write(f"{base}/x{bit}.png", (((full[...,0]^full[...,1]^full[...,2]) >> bit) & 1) * 255)

def search(name, arr):
    for order in ["RGB","BGR","R","G","B"]:
        sel = arr[..., ["RGB".index(c) for c in order]]
        for bit, (scan, a) in itertools.product((0,1,2), (("row", sel), ("col", sel.transpose(1,0,2)))):
            bits = ((a >> bit) & 1).reshape(-1)
            for bo in ("big","little"):
                d = np.packbits(bits, bitorder=bo).tobytes(); lab = f"{name} {order} bit{bit} {scan} {bo}"
                i = d.find(b"BYPASS")
                if i >= 0: print("FLAG?", lab, d[i:i+100])
                m = re.match(rb"[\x00-\xff]{0,4}?([\x20-\x7e]{10,})", d)
                if m: print("text", lab, m.group(1)[:80])
                for sig in (b"\x89PNG", b"PK\x03\x04", b"%PDF", b"\xff\xd8\xff"):
                    if sig in d[:64]: print("sig", sig, lab)
search("full", full)
for n, a in ims.items(): search(n, a)
