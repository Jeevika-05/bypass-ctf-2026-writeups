import struct, sys, zlib
from pathlib import Path

path = Path(sys.argv[1])
data = path.read_bytes()
print(f"Size: {len(data)} bytes")
print(f"Magic: {data[:8]!r}")

pos = 8
chunks = []
while pos < len(data):
    length = struct.unpack(">I", data[pos:pos+4])[0]
    ctype = data[pos+4:pos+8]
    cdata = data[pos+8:pos+8+length]
    crc = data[pos+8+length:pos+12+length]
    chunks.append((ctype.decode('latin1'), length))
    if ctype in (b'tEXt', b'zTXt', b'iTXt', b'tIME', b'pHYs', b'iCCP'):
        print(f"  Chunk {ctype!r} len={length}: {cdata[:200]!r}")
    pos += 12 + length
    if ctype == b'IEND':
        break

print(f"Chunks: {len(chunks)}")
from collections import Counter
print(f"Chunk counts: {Counter(c[0] for c in chunks)}")
print(f"Trailing bytes after IEND: {len(data) - pos}")
if len(data) - pos > 0:
    print(f"  Trailing preview: {data[pos:pos+200]!r}")

# Check IHDR
w, h, bit_depth, color_type, comp, filt, interlace = struct.unpack(">IIBBBBB", data[16:29])
print(f"IHDR: {w}x{h} bit_depth={bit_depth} color_type={color_type} comp={comp} filt={filt} interlace={interlace}")

for mod in ['PIL', 'numpy', 'cv2', 'pytesseract', 'easyocr', 'scipy']:
    try:
        __import__(mod)
        print(f"Has {mod}")
    except ImportError:
        print(f"Missing {mod}")
