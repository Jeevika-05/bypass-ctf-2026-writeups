import sys,collections
from PIL import Image
import numpy as np
im=Image.open(sys.argv[1]); a=np.array(im)
pal=im.getpalette()[:768]; cols=[tuple(pal[i*3:i*3+3]) for i in range(256)]
g=collections.defaultdict(list)
for i,c in enumerate(cols): g[c].append(i)
rank=np.zeros(256,np.uint8); grp=np.zeros(256,np.int32)
for gi,(c,l) in enumerate(g.items()):
    assert len(l)==4
    for r,i in enumerate(sorted(l)): rank[i]=r; grp[i]=gi
r=rank[a]
# canonical image
Image.fromarray(np.array([cols[i] for i in range(256)],np.uint8)[a]).save('canon.png')
# rank map visual
Image.fromarray((r*85).astype(np.uint8)).save('rank.png')
for k in range(4): Image.fromarray(((r==k)*255).astype(np.uint8)).resize((768,768)).save(f'rank_eq{k}.png')
np.save('rank.npy',r)
