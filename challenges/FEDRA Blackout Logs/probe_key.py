# find which "previous" string opens a sequence (zlib header + full inflate)
import hashlib, struct, sys, zlib, itertools
d = open("archive.bin", "rb").read()
seq = int(sys.argv[1])
chunks = {}
for i in range(0, len(d), 512):
    s = d[i:i + 512]
    if s[:4] == b"PLX4":
        q, p, t, n = struct.unpack_from(">HHHH", s, 4)
        if q == seq and zlib.crc32(s[:12 + n]) == int.from_bytes(s[12 + n:16 + n], "big"):
            chunks[p] = s[12:12 + n]
blob = b"".join(chunks[p] for p in sorted(chunks))
atoms = [b"DISPATCH-6B135D94C2FF86ABE173F6AAD456048318C448D4A7F0D180"] + [open(f, "rb").read() for f in sys.argv[2:]]
for r in range(1, len(atoms) + 1):
    for c in itertools.permutations(atoms, r):
        for sep in (b"\n", b""):
            for dom in (b"BA",):
                for q in (seq, seq - 1):
                    prev = sep.join(c)
                    ks = hashlib.shake_256(dom + struct.pack(">I", q) + prev).digest(len(blob))
                    try:
                        out = zlib.decompress(bytes(x ^ y for x, y in zip(blob, ks)))
                    except zlib.error:
                        continue
                    print("HIT", q, prev, out[:40])
