from PIL import Image
im=Image.open('screenshots/xor.png')
im.crop((0,0,1059,205)).resize((2118,410),Image.NEAREST).save('work/header.png')
im.crop((168,216,312,360)).resize((864,864),Image.NEAREST).save('work/stone0.png')
