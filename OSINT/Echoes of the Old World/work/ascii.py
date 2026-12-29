from PIL import Image
im = Image.open('work/qr_t100.png').convert('L')
print(im.size)
for y in range(33):
    print(''.join('#' if im.getpixel(((x+4)*10+5,(y+4)*10+5))<128 else '.' for x in range(33)))
