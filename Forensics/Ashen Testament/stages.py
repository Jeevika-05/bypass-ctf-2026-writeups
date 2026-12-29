"""Reassemble PLX4 stages and decrypt them in order."""
import sys, zlib, struct, hashlib, collections, json, os
d = open(sys.argv[1], 'rb').read()
parts = collections.defaultdict(lambda: collections.defaultdict(set))
nparts = collections.defaultdict(set)
for i in range(len(d) // 512):
    s = d[i*512:(i+1)*512]
    if s[:4] != b'PLX4': continue
    seq, part, n, size = struct.unpack('>4H', s[4:12])
    if size > 496: continue
    if zlib.crc32(s[:12+size]) != int.from_bytes(s[12+size:16+size], 'big'): continue
    parts[seq][part].add(s[12:12+size]); nparts[seq].add(n)

def cipher(seq):
    n = nparts[seq]
    assert len(n) == 1, (seq, n)
    n = n.pop(); nparts[seq].add(n)
    for p in range(n):
        assert len(parts[seq][p]) == 1, (seq, p, len(parts[seq][p]))
    return b''.join(next(iter(parts[seq][p])) for p in range(n))

def decrypt(seq, previous):
    c = cipher(seq)
    ks = hashlib.shake_256(b'AT' + struct.pack('>I', seq) + previous.encode()).digest(len(c))
    return zlib.decompress(bytes(a ^ b for a, b in zip(c, ks)))

def unpack(blob):
    off = blob.index(b'{') - 8
    hl, fc = struct.unpack('>II', blob[off:off+8]); off += 8
    header = json.loads(blob[off:off+hl]); off += hl
    files = {}
    for _ in range(fc):
        nl, sz = struct.unpack('>HI', blob[off:off+6]); off += 6
        name = blob[off:off+nl].decode(); off += nl
        files[name] = blob[off:off+sz]; off += sz
    return header, files

if __name__ == '__main__':
    print('stages', sorted(parts)[:5], '...', len(parts))
    dispatch = open('work/dispatch.bin').read()
    blob = decrypt(1, dispatch)
    print(blob[:16])
    header, files = unpack(blob)
    print(json.dumps(header, indent=1)[:4000])
    for k, v in files.items():
        print('=====', k, len(v))
        os.makedirs('work/stage01', exist_ok=True)
        open(os.path.join('work/stage01', os.path.basename(k)), 'wb').write(v)
        print(ascii(v[:300]))
