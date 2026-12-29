"""List RIFF chunks of the WAV and dump every non-audio chunk. usage: chunks.py WAV"""
import struct, sys
d = open(sys.argv[1], "rb").read()
print("file size", len(d), "riff size", struct.unpack("<I", d[4:8])[0])
p = 12
while p + 8 <= len(d):
    cid, n = d[p:p+4], struct.unpack("<I", d[p+4:p+8])[0]
    print(f"--- chunk {cid!r} at {p} size {n}")
    if cid != b"data":
        print(d[p+8:p+8+n].decode("utf-8", "replace"))
    p += 8 + n + (n & 1)
print("end of last chunk", p)
