#!/usr/bin/env python3
"""Decrypt and parse PLR4 records.  python -E -P records.py N  (needs work/rec/aN-1.txt for N>1)"""
import hashlib, json, struct, sys, zlib
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import stage5

rec = here / "work" / "rec"
rec.mkdir(exist_ok=True)
dispatch = b"".join(p for _, _, p, _ in stage5.chain)
PK = stage5.packets()


def previous(n):
    return dispatch if n == 1 else (rec / f"a{n - 1}.txt").read_bytes()


def decrypt(n, prev):
    options = [sorted(v) for _, v in sorted(PK[n].items())]
    assert all(len(v) == 1 for v in options), "ambiguous fragment"
    body = b"".join(v[0] for v in options)
    ks = hashlib.shake_256(stage5.cfg["domain"].encode() + struct.pack(">I", n) + prev).digest(len(body))
    return zlib.decompress(bytes(a ^ b for a, b in zip(body, ks)))


def parse(plain):
    """-> list of (header dict, {name: bytes})"""
    assert plain[:4] == b"PLR4", plain[:64]
    i, out = 4, []
    while i < len(plain):
        hl, count = struct.unpack_from(">II", plain, i)
        i += 8
        header = json.loads(plain[i:i + hl])
        i += hl
        files = {}
        for _ in range(count):
            nl, size = struct.unpack_from(">HI", plain, i)
            i += 6
            name = plain[i:i + nl].decode()
            i += nl
            files[name] = plain[i:i + size]
            i += size
        out.append((header, files))
    return out


if __name__ == "__main__":
    from show import brief
    sys.stdout.reconfigure(encoding="utf-8")
    n = int(sys.argv[1])
    for k, (h, files) in enumerate(parse(decrypt(n, previous(n)))):
        print(f"\n## [{k}]", json.dumps(h)[:2000])
        for name, b in files.items():
            try:
                print("  FILE", name, len(b), brief(json.loads(b)))
            except ValueError:
                print("  FILE", name, len(b), b[:200])
