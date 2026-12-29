"""Walk the RIFF/AVI structure of work/footage.avi and summarise every chunk (stdlib only)."""
import collections, os, struct, sys

path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "work", "footage.avi")
f = open(path, "rb")
data = f.read()
print("size", len(data), data[:4], data[8:12])


def walk(pos, end, depth, out):
    while pos + 8 <= end:
        cid, size = data[pos:pos + 4], struct.unpack("<I", data[pos + 4:pos + 8])[0]
        body = pos + 8
        if cid in (b"RIFF", b"LIST"):
            out.append((depth, pos, cid, data[body:body + 4], size))
            walk(body + 4, min(body + size, end), depth + 1, out)
        else:
            out.append((depth, pos, cid, None, size))
        pos = body + size + (size & 1)
    return pos


chunks = []
last = walk(12, len(data), 0, chunks)
print("walk ended at", last, "of", len(data))
kinds = collections.Counter()
for depth, pos, cid, lt, size in chunks:
    if lt or cid not in (b"00dc", b"00db", b"01wb", b"00wb"):
        if cid in (b"RIFF", b"LIST") or True:
            pass
    kinds[cid] += 1
print(kinds.most_common(30))
shown = 0
for depth, pos, cid, lt, size in chunks:
    if cid in (b"00dc", b"00db", b"01wb"):
        continue
    print("  " * depth, pos, cid, lt, size)
    shown += 1
    if shown > 80:
        print("...")
        break
