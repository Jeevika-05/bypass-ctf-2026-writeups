import numpy as np
from PIL import Image
a=np.array(Image.open('work/The_Brick_Tax.png')).astype(int)
dr=a[...,0]-a[...,1]; db=a[...,2]-a[...,1]
for n,d in (('R-G',dr),('B-G',db)):
    for val in (2,4):
        y,x=np.nonzero(d==val)
        print(n,val,len(y),'y',sorted(set(y.tolist())),'x',sorted(set(x.tolist())))
    print(n,'sample rows'); print(d[100:106,100:124])
    print(d[0:8,0:24])
