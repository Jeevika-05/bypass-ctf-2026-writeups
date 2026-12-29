"""Map where R/G/B LSBs stop agreeing (overwritten data looks different from camera noise)."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pnglib
base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "work")
full = np.load(f"{base}/full.npy")
l = full & 1
eq = ((l[...,0]==l[...,1]) & (l[...,1]==l[...,2])).astype(float)
# expected agreement given the pixel colours, for reference
print("overall agree", eq.mean().round(3))
B = 8
h, w = eq.shape
m = eq[:h//B*B, :w//B*B].reshape(h//B, B, w//B, B).mean(axis=(1,3))
pnglib.write(f"{base}/agree_map.png", np.kron(np.clip(m*255*1.3, 0, 255), np.ones((B,B))))
r = eq.mean(axis=1)
print("rows 296-304", r[296:305].round(3))
print("lowest rows", np.argsort(r)[:10], np.sort(r)[:10].round(3))
for a,b in ((296,300),(300,301),(301,304)):
    s = eq[a:b]; print(a,b,"x<272:",s[:, :272].mean().round(3),"272-336:",s[:,272:336].mean().round(3),">336:",s[:,336:].mean().round(3))
