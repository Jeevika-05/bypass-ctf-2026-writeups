#!/usr/bin/env python3
"""Split the data appended after the BMP: SNTRAIL1 JSON block, then whatever follows."""
import io, json, struct, zipfile
from pathlib import Path

here = Path(__file__).resolve().parent
data = (here / "Firefly_Darkroom.bmp").read_bytes()
tail = data[struct.unpack_from("<I", data, 2)[0]:]
assert tail[:8] == b"SNTRAIL1"
n = struct.unpack_from("<I", tail, 8)[0]
meta = json.loads(tail[12:12 + n])
rest = tail[12 + n:]
(here / "work" / "meta.json").write_text(json.dumps(meta, indent=1))
(here / "work" / "rest.bin").write_bytes(rest)
print("json bytes", n, "rest", len(rest), "rest head", rest[:64])
print("top keys", {k: (type(v).__name__, len(v) if hasattr(v, "__len__") else v) for k, v in meta.items()})
for k, v in meta.items():
    if k != "panels":
        print(k, "=", json.dumps(v)[:1500])
p = meta["panels"][0]
print("panel keys", list(p), "count", len(meta["panels"]))
if zipfile.is_zipfile(io.BytesIO(rest)):
    z = zipfile.ZipFile(io.BytesIO(rest))
    for i in z.infolist():
        print("zip", i.filename, i.file_size, i.flag_bits, i.compress_type, i.comment)
    print("zip comment", z.comment)
