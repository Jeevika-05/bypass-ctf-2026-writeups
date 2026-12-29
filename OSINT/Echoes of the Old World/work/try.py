import zxingcpp, numpy as np
from PIL import Image
im = Image.open('work/qr_t100.png').convert('L')
m = np.array([[im.getpixel(((x+4)*10+5,(y+4)*10+5))<128 for x in range(33)] for y in range(33)])
for name,a in [('plain',m),('transposed',m.T),('inverted',~m)]:
    for s in (1,3,4,8):
        out = np.pad(np.where(a,0,255).astype(np.uint8),4,constant_values=255).repeat(s,0).repeat(s,1)
        for pure in (True,False):
            for r in zxingcpp.read_barcodes(Image.fromarray(out), is_pure=pure, return_errors=True):
                print(name,s,pure,r.valid,getattr(r,'error',None),repr(r.text), r.ec_level)
