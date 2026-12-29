import struct, zlib, re, base64, hashlib, math
from collections import Counter
from PIL import Image

PATH = r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\The_Ladder_Tax.png"

with open(PATH, "rb") as f:
    data = f.read()

print(f"Size: {len(data)} bytes")
print(f"SHA256: {hashlib.sha256(data).hexdigest()}")
print(f"Magic: {data[:8]!r}")

# Parse PNG chunks
pos = 8
chunks = []
while pos + 8 <= len(data):
    length, ctype = struct.unpack(">I4s", data[pos:pos+8])
    cdata = data[pos+8:pos+8+length]
    crc_stored = struct.unpack(">I", data[pos+8+length:pos+12+length])[0]
    crc_calc = zlib.crc32(ctype + cdata) & 0xffffffff
    ok = crc_stored == crc_calc
    chunks.append((pos, ctype.decode("latin1"), length, ok))
    if ctype in (b"tEXt", b"zTXt", b"iTXt", b"acTL", b"fcTL", b"eXIf", b"IHDR"):
        preview = cdata[:200]
        print(f"  CHUNK @{pos}: {ctype.decode('latin1')} len={length} crc_ok={ok} data={preview!r}")
    elif ctype not in (b"IDAT", b"fdAT", b"IEND"):
        print(f"  CHUNK @{pos}: {ctype.decode('latin1')} len={length} crc_ok={ok} data={cdata[:80]!r}")
    pos += 12 + length
    if ctype == b"IEND":
        print(f"  CHUNK @{pos-12-length}: IEND len={length} crc_ok={ok}")
        break

print(f"Total chunks up to IEND: {len(chunks)}")
print("Chunk counts:", Counter(c[1] for c in chunks))
bad_crc = [c for c in chunks if not c[3]]
if bad_crc:
    print(f"BAD CRC chunks: {len(bad_crc)} -> {bad_crc[:10]}")

if pos < len(data):
    trailer = data[pos:]
    print(f"TRAILING DATA after IEND: {len(trailer)} bytes")
    print(f"  head: {trailer[:128]!r}")
    print(f"  tail: {trailer[-128:]!r}")

# Embedded signatures
sigs = {
    b"\x89PNG\r\n\x1a\n": "PNG",
    b"\xff\xd8\xff\xe0": "JPEG_E0",
    b"\xff\xd8\xff\xe1": "JPEG_E1",
    b"GIF8": "GIF",
    b"PK\x03\x04": "ZIP",
    b"%PDF": "PDF",
    b"Rar!\x1a\x07": "RAR",
    b"7z\xbc\xaf\x27\x1c": "7Z",
    b"\x1f\x8b\x08": "GZIP",
    b"BZh": "BZIP2",
    b"RIFF": "RIFF",
}
print("\nEmbedded signatures:")
for sig, name in sigs.items():
    hits = [m.start() for m in re.finditer(re.escape(sig), data)]
    if hits and not (sig == b"\x89PNG\r\n\x1a\n" and hits == [0]):
        print(f"  {name}: {hits[:20]} (total {len(hits)})")

# PIL info
im = Image.open(PATH)
print(f"\nPIL: format={im.format} mode={im.mode} size={im.size} n_frames={getattr(im, 'n_frames', 1)}")
print("PIL info keys:", list(im.info.keys()))
for k, v in im.info.items():
    print(f"  info[{k!r}] = {str(v)[:200]}")

# Flag hunt in raw bytes
word = b"BYPASS_CTF"
print("\nRaw flag hunt:")
for label, buf in [("plain", data), ("rev", data[::-1])]:
    for m in re.finditer(re.escape(word), buf, re.I):
        print(f"  {label} @{m.start()}: {buf[max(0,m.start()-8):m.start()+80]!r}")
for enc in ("utf-16le", "utf-16be"):
    idx = data.find(word.decode().encode(enc))
    if idx >= 0:
        print(f"  {enc} @{idx}: {data[idx:idx+160]!r}")
for k in range(1, 256):
    x = bytes(c ^ k for c in word)
    idx = data.find(x)
    if idx >= 0:
        print(f"  xor 0x{k:02x} @{idx}: {bytes(c^k for c in data[idx:idx+80])!r}")
