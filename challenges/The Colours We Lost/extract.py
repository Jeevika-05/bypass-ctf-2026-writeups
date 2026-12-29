from PIL import Image
import numpy as np
a = np.array(Image.open('The_Colours_We_Lost.png').convert('RGB')).astype(int)
for i, name in enumerate('RGB'):
    others = [j for j in range(3) if j != i]
    excess = a[..., i] - (a[..., others[0]] + a[..., others[1]]) // 2
    Image.fromarray(np.clip(excess * 120, 0, 255).astype(np.uint8)).save(f'screenshots/ex_{name}.png')
