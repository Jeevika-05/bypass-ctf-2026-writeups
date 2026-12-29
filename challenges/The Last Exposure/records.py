"""Render the hidden overlay of every replay frame (frame minus the exposure it claims to repeat) into one sheet."""
import numpy as np, frames
from PIL import Image
F, _ = frames.load()
A = F[:, :238].astype(np.float32)
DEV = [(114,1108),(144,1119),(149,1118),(179,1140),(193,1189),(212,1170),(249,1240),(251,1230),(375,1349),(390,1352),
       (414,1376),(444,1398),(511,1475),(546,1530),(568,1551),(610,1567),(622,1603),(699,1689),(762,1731),(858,1822)]
def overlay(i, c):
    d = A[i] - A[c - 1000]
    return np.clip(128 + 30 * (d - np.median(d)), 0, 255).astype(np.uint8)
if __name__ == "__main__":
    import sys
    tiles = [overlay(i, c)[0:150, 0:380] for i, c in DEV]
    rows = []
    for k in range(0, 20, 2):
        rows.append(np.hstack(tiles[k:k + 2]))
    for part in range(2):
        Image.fromarray(np.vstack(rows[part * 5:(part + 1) * 5])).save("work/png/records%d.png" % part)
