"""Load footage.avi frames as a numpy array (960,270,480). BMP rows are bottom-up; flipped to top-down here."""
import os, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
def load(path=os.path.join(HERE, "work", "footage.avi")):
    d = open(path, "rb").read()
    pos, out = 1236 + 12, []
    while len(out) < 960:
        size = struct.unpack("<I", d[pos + 4:pos + 8])[0]
        out.append(np.frombuffer(d, np.uint8, size, pos + 8).reshape(270, 480)[::-1])
        pos += 8 + size + (size & 1)
    pal = np.frombuffer(d, np.uint8, 1024, 212).reshape(256, 4)
    return np.stack(out), pal
if __name__ == "__main__":
    F, pal = load()
    print(F.shape, F.dtype, "palette identity grey:", bool((pal[:, 0] == np.arange(256)).all() and (pal[:, 1] == np.arange(256)).all()))
    m = F.reshape(960, -1)
    print("global min/max", F.min(), F.max())
    print("per-frame mean (every 40):", [round(float(x), 1) for x in m.mean(1)[::40]])
    diff = np.abs(np.diff(F.astype(np.int16), axis=0)).reshape(959, -1)
    print("mean abs diff per frame, quantiles:", np.percentile(diff.mean(1), [0, 25, 50, 75, 90, 99, 100]).round(2))
    nz = (diff > 0).mean(1)
    print("fraction pixels changed per step, quantiles:", np.percentile(nz, [0, 25, 50, 75, 90, 99, 100]).round(3))
    top = np.argsort(diff.mean(1))[::-1][:25]
    print("largest-change steps (i->i+1):", sorted(top.tolist()))
    low = np.argsort(diff.mean(1))[:15]
    print("smallest-change steps:", sorted(low.tolist()))
    from PIL import Image
    os.makedirs(os.path.join(HERE, "work", "png"), exist_ok=True)
    for i in (0, 1, 2, 100, 480, 959):
        Image.fromarray(F[i]).save(os.path.join(HERE, "work", "png", "f%03d.png" % i))
