import numpy as np, pickle
from PIL import Image
im=Image.open('The_Drawer_Ledger.png'); a=np.array(im)
pal=im.getpalette()[:768]; cols=[tuple(pal[i*3:i*3+3]) for i in range(256)]
gid={}; grp=np.zeros(256,int)
for i,c in enumerate(cols): grp[i]=gid.setdefault(c,len(gid))
members={}
for i in range(256): members.setdefault(grp[i],[]).append(i)
rank=np.zeros(256,int)
for g,l in members.items():
    for r,i in enumerate(sorted(l)): rank[i]=r
n=288
# T[ty,tx] = dict group->rank
tiles=[[None]*n for _ in range(n)]
for ty in range(n):
    for tx in range(n):
        t=a[ty*8:ty*8+8,tx*8:tx*8+8]
        d={}
        for v in np.unique(t): d[int(grp[v])]=int(rank[v])
        tiles[ty][tx]=d
pickle.dump((tiles,dict(members)),open('tiles.pkl','wb'))
ng=np.array([[len(tiles[y][x]) for x in range(n)] for y in range(n)])
print(np.bincount(ng.ravel()))
Image.fromarray((ng*30).astype(np.uint8)).resize((864,864),Image.NEAREST).save('ngroups.png')
# first-group rank map
m=np.array([[tiles[y][x][min(tiles[y][x])] for x in range(n)] for y in range(n)])
Image.fromarray((m*85).astype(np.uint8)).resize((864,864),Image.NEAREST).save('tilerank.png')
