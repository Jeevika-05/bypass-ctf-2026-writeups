#!/usr/bin/env python3
"""Aster Meridian: atlas letters under the numbered plate markers -> Base32 -> flag.
usage: python solve.py [Aster_Meridian.png]   (needs Pillow, numpy, solve_match.py)"""
import base64, sys
import numpy as np
from PIL import Image
from solve_match import img, orient

# plate -> (atlas row, atlas col, orientation), the only fit to the survey distances (pick.py)
PLACE = dict(A=(16,2,3), B=(58,44,3), C=(72,44,0), D=(72,2,0), E=(30,58,0), F=(58,72,5))
ORIGIN = dict(A=(1020,112), B=(1308,112), C=(1596,112), D=(1020,438), E=(1308,438), F=(1596,438))
# marker number -> pixel centre of its white label, read off the picture
MARKS = {
 "A": "1081,273 1081,323 1131,373 1156,123 1256,323 1081,248 1081,223 1106,198 1031,373 1081,298 1206,223 1206,123 1031,273 1031,348 1181,223 1031,198",
 "B": "1544,348 1519,148 1319,373 1494,348 1369,173 1544,323 1394,223 1394,273 1494,148 1444,248 1444,198 1319,123 1394,373 1369,348 1544,373 1369,373",
 "C": "1732,298 1607,248 1832,298 1782,298 1782,173 1782,148 1732,248 1607,173 1832,248 1682,273 1807,298 1657,148 1757,148 1757,298 1807,148",
 "D": "1206,549 1156,674 1106,574 1081,624 1131,549 1281,474 1106,599 1081,574 1081,524 1281,449 1181,699 1206,499 1231,674 1156,549 1031,599",
 "E": "1394,574 1444,699 1544,499 1394,649 1494,499 1344,649 1469,474 1519,474 1344,549 1494,699 1519,699 1544,574 1394,449 1544,449 1444,549",
 "F": "1807,599 1657,624 1857,474 1857,524 1782,674 1682,524 1732,599 1682,574 1707,599 1857,649 1632,599 1857,449 1632,449 1857,499 1607,624",
}

def atlas_cells():
    """(row, col) in the atlas for every marker, in order A01.. A16, B01.. F15."""
    index = np.arange(121).reshape(11, 11)
    for k in "ABCDEF":
        row, col, o = PLACE[k]
        turned = orient(index, o)
        x0, y0 = ORIGIN[k]
        for xy in MARKS[k].split():
            x, y = map(int, xy.split(","))
            pr, pc = (y - y0) // 25, (x - x0) // 25
            (r,), (c,) = np.nonzero(turned == pr*11 + pc)
            yield k, row + int(r), col + int(c)

def check_marks():
    """every white label box on each plate is listed exactly once"""
    white = (np.abs(img.astype(int) - (251, 248, 235)).sum(2) < 4)
    for k, (x0, y0) in ORIGIN.items():
        found = {(r, c) for r in range(11) for c in range(11) if white[y0+25*r:y0+25*r+25, x0+25*c:x0+25*c+25].sum() > 30}
        mine = [((int(y)-y0)//25, (int(x)-x0)//25) for x, y in (s.split(",") for s in MARKS[k].split())]
        assert set(mine) == found and len(mine) == len(found), (k, len(found), sorted(found ^ set(mine)))

def glyph(r, c):
    return img[90+10*r:100+10*r, 35+10*c:45+10*c].sum(2) < 200

# letters of the 92 marked cells, read from glyphs.png (python solve.py writes it)
TEXT = ("IREVGUCBKRBUQLJQ"
        "GE3DEOKDIMYEGRJQ"
        "GAYUCNJXHFCDKNJ"
        "UII4EIRRQGE4EMN"
        "KCGVCEIMCGGVDEI"
        "OJZG4YDKQKDIFCA")

if __name__ == "__main__":
    check_marks()
    cells = list(atlas_cells())
    sheet = Image.new("L", (16*14*8, 6*14*8), 255)
    seen = dict.fromkeys("ABCDEF", 0)
    for k, r, c in cells:
        g = Image.fromarray(np.where(glyph(r, c), 0, 255).astype(np.uint8)).resize((80, 80), Image.NEAREST)
        sheet.paste(g, (seen[k]*112 + 16, "ABCDEF".index(k)*112 + 16)); seen[k] += 1
    sheet.save("glyphs.png")
    print(len(cells), "marked cells; glyph sheet written to glyphs.png")
    if TEXT:
        print("base32:", TEXT)
        print(base64.b32decode(TEXT + "=" * (-len(TEXT) % 8)).decode())
