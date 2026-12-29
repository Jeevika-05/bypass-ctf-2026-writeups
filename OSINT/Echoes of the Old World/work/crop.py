from PIL import Image
im = Image.open('work/somewhere.png').convert('RGB')
im.crop((170,335,310,475)).resize((840,840), Image.NEAREST).save('work/qr_crop.png')
im.crop((110,150,360,320)).resize((1000,680), Image.NEAREST).save('work/top_crop.png')
im.crop((330,100,482,420)).resize((608,1280), Image.LANCZOS).save('work/shop_crop.png')
