#!/usr/bin/env python3
"""XOR the LSB planes of the four radiographs, then decode the transmission."""
import io, os, zipfile
import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
with zipfile.ZipFile(os.path.join(here, "The_Breath_We_Lost.zip")) as z:
    planes = [np.array(Image.open(io.BytesIO(z.read(f"Patient_0{i}.png"))))[..., 0] & 1
              for i in range(1, 5)]
out = planes[0] ^ planes[1] ^ planes[2] ^ planes[3]
os.makedirs(os.path.join(here, "screenshots"), exist_ok=True)
Image.fromarray((out * 255).astype(np.uint8)).save(os.path.join(here, "screenshots", "lexicon.png"))

# Vocabulary transcribed from screenshots/lexicon.png
pairs = """ash a bog b cap c dew d elm e fog f gap g hex h ivy i jar j kit k log l mud m
net n oak o pod p qat q rag r sap s tar t urn u vet v web w axe x yam y zip z
ape A bat B cup C fin F pin P sun S tin T yak Y rut _ den { lid }""".split()
lex = dict(zip(pairs[::2], pairs[1::2]))
msg = ("bat yak pin ape sun sun rut cup tin fin den elm net dew urn rag elm rut ash net dew "
       "rut sap urn rag vet ivy vet elm lid")
print("".join(lex[w] for w in msg.split()))
