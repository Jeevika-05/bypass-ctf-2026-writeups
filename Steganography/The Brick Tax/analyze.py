import numpy as np
from PIL import Image
a=np.array(Image.open('work/The_Brick_Tax.png')).astype(int)
r,g,b=a[...,0],a[...,1],a[...,2]
print('R!=G',(r!=g).sum(),'R!=B',(r!=b).sum(),'G!=B',(g!=b).sum())
for d in (r-g,b-g):
    v,c=np.unique(d,return_counts=True); print(list(zip(v.tolist(),c.tolist()))[:20])
for i,n in enumerate('RGB'):
    for bit in range(3):
        p=(a[...,i]>>bit)&1
        print(n,bit,round(p.mean(),4))
        Image.fromarray((p*255).astype(np.uint8)).save(f'work/{n}{bit}.png')
v,c=np.unique(g,return_counts=True); print('levels',len(v)); print(c[:64].tolist())
Image.fromarray(np.clip((r-g)*40+128,0,255).astype(np.uint8)).save('work/rg.png')
Image.fromarray(np.clip((b-g)*40+128,0,255).astype(np.uint8)).save('work/bg.png')
