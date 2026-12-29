"""Decode AVI headers, compare idx1 with real chunk positions, list frame size anomalies (stdlib)."""
import collections, os, struct, sys
path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "work", "footage.avi")
d = open(path, "rb").read()
avih = struct.unpack("<14I", d[32:32 + 56]); print("avih usPerFrame,maxBps,pad,flags,frames,initFrames,streams,bufsz,w,h:", avih[:10])
strh = d[108:108 + 56]; print("strh type/handler/flags:", strh[:4], strh[4:8], struct.unpack("<I", strh[8:12]))
print("strh scale/rate/start/length/bufsz/quality/sample:", struct.unpack("<7I", strh[20:48]), struct.unpack("<4h", strh[48:56]))
bih = struct.unpack("<IiiHHIIiiII", d[172:172 + 40]); print("bih size,w,h,planes,bpp,comp,imgsize,xppm,yppm,clrused,clrimp:", bih)
pal = d[212:212 + 1024]
print("palette entries (BGRA) first 16:", [tuple(pal[i:i + 4]) for i in range(0, 64, 4)])
movi = 1236 + 12
# real frames
pos, frames = movi, []
end = 1236 + 8 + 124423684
while pos + 8 <= end:
    cid, size = d[pos:pos + 4], struct.unpack("<I", d[pos + 4:pos + 8])[0]
    frames.append((pos, cid, size)); pos += 8 + size + (size & 1)
print("frames", len(frames), "sizes", collections.Counter(s for _, _, s in frames).most_common(5))
idx = d[124424928 + 8:124424928 + 8 + 15360]
entries = [struct.unpack("<4sIII", idx[i:i + 16]) for i in range(0, len(idx), 16)]
print("idx entries", len(entries), "first", entries[:3])
bad = []
for n, ((cid, fl, off, sz), (pos, rcid, rsz)) in enumerate(zip(entries, frames)):
    # offset is relative to 'movi' fourcc (movi list start+8)
    if cid != rcid or sz != rsz or off != pos - (1236 + 8):
        bad.append((n, cid, fl, off, sz, pos - (1236 + 8), rsz))
print("idx mismatches:", len(bad), bad[:10])
print("idx flags:", collections.Counter(fl for _, fl, _, _ in entries))
offs = [e[2] for e in entries]
print("idx order sorted:", offs == sorted(offs), "dups:", len(offs) - len(set(offs)))
