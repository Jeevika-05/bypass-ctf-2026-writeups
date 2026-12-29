from PIL import Image
g = Image.open('work/somewhere.png').convert('L')
TL, TR, BL, BR = (188.0,354.7), (289.3,352.2), (190.5,455.3), (290.3,453.0)
w = g.transform((740,740), Image.QUAD, (*TL,*BL,*BR,*TR), Image.BICUBIC)
w.point(lambda p: 255 if p>105 else 0).save('work/qr_warp.png')
