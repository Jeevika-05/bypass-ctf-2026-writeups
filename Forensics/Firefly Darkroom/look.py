#!/usr/bin/env python3
"""Enlarge the BMP and print basic structure. Run: python -E -P look.py"""
from pathlib import Path
from PIL import Image

here = Path(__file__).resolve().parent
im = Image.open(here / "Firefly_Darkroom.bmp").convert("RGB")
im.resize((im.width * 4, im.height * 4), Image.NEAREST).save(here / "work" / "big.png")
print(im.size, "colors:", len(im.getcolors(100000)))
data = (here / "Firefly_Darkroom.bmp").read_bytes()
print("file len", len(data), "header size", int.from_bytes(data[2:6], "little"),
      "trailing", len(data) - int.from_bytes(data[2:6], "little"))
