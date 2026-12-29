import sys, re
import numpy as np
from PIL import Image
a=[np.array(Image.open(f'Patient_0{i}.png'))[...,0] for i in range(1,5)]
x=a[0]^a[1]^a[2]^a[3]
for bit in range(8):
    p=(x>>bit)&1
    print('bit',bit,'ones',int(p.sum()))
    Image.fromarray((p*255).astype(np.uint8)).save(f'xor_bit{bit}.png')
    for order,v in (('row',p.ravel()),('col',p.T.ravel())):
        for bo in ('big','little'):
            b=np.packbits(v,bitorder=bo).tobytes()
            s=re.findall(rb'[ -~\n\r\t]{8,}',b)
            if s or b[:4] in (b'PK\x03\x04',b'\x89PNG'): print(' ',order,bo,b[:32].hex(),s[:5])
