import struct, hashlib, zlib, base64
from pathlib import Path

BASE = Path(__file__).resolve().parent
data = (BASE / "work/Sable_Waypoint.png").read_bytes()

# Parse aSTr chunks
chunks = {}
pos = 8
while pos < len(data):
    length = struct.unpack(">I", data[pos:pos+4])[0]
    ctype = data[pos+4:pos+8]
    cdata = data[pos+8:pos+8+length]
    pos += 12 + length
    if ctype == b'aSTr':
        seq = struct.unpack(">I", cdata[:4])[0]
        chunks[seq] = cdata[4:]
    if ctype == b'IEND':
        break

print(f"Loaded {len(chunks)} aSTr chunks")

def try_decrypt(seq, prev_bytes):
    ct = chunks[seq]
    h = hashlib.shake_256(b"SW" + struct.pack(">I", seq) + prev_bytes).digest(len(ct))
    pt = bytes(a ^ b for a, b in zip(ct, h))
    try:
        dec = zlib.decompress(pt)
        return dec
    except Exception as e:
        return None

A = "IREVGUCBKRBUQLJV"
B = "IYZTCMBQGY4TCQKE"
C = "GIYUENRZIQ4UGOJ"
D = "QGM2UMOCCIIYDKQ"
E = "JSHE2TGOBUHBBTE"
F = "MZQHA4ECOKDGQZQ"

raw_b32 = A + B + C + D + E + F
print("raw_b32 len:", len(raw_b32), raw_b32)

# Try raw B32 string as prev_bytes, AND decoded bytes (padded with ====), AND trimmed
candidates = [
    ("raw_ascii", raw_b32.encode("utf-8")),
    ("raw_ascii_lf", (raw_b32 + "\n").encode("utf-8")),
]
try:
    b32_dec = base64.b32decode(raw_b32 + "====")
    print("b32decode len:", len(b32_dec), "repr:", repr(b32_dec))
    candidates.append(("b32_dec", b32_dec))
except Exception as e:
    print("b32decode failed:", e)

# Also check if decoded ASCII has trailing junk or check with U/V flips on A04, A06, A12, A16, C04, C12, D05, E10
for name, prev in candidates:
    res = try_decrypt(1, prev)
    if res:
        print(f"SUCCESS with {name}! len={len(res)}")
        print(res[:500].decode("utf-8", "replace"))
        break
else:
    print("Initial tries failed, checking decoded string...")
