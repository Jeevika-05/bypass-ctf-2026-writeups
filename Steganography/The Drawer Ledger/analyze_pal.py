import sys
from PIL import Image
from collections import Counter
im=Image.open(sys.argv[1]); print(im.mode,im.size,im.info.keys())
pal=im.getpalette()[:768]; cols=[tuple(pal[i*3:i*3+3]) for i in range(256)]
idx=list(im.getdata()); c=Counter(idx)
print("used indices",len(c))
d=Counter(cols); print("unique colors",len(d),"dups",sum(1 for v in d.values() if v>1))
for i in sorted(c): print(i,cols[i],c[i])
