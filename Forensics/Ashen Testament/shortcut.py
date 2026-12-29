"""Shortcut test: does any stage open with a tiny answer (an integer, or a yes/no-style word)?"""
import sys, zlib, struct, hashlib
from multiprocessing import Pool
LIMIT = 2_000_000
IMG = 'work/Ashen_Testament.img'
exec(open('stages.py').read().split("if __name__")[0].replace('sys.argv[1]', 'IMG'))
def run(seq):
    c = cipher(seq)
    pre = b'AT' + struct.pack('>I', seq)
    heads = {bytes((0x78 ^ c[0], f ^ c[1])) for f in (0x01, 0x5e, 0x9c, 0xda)}
    base = hashlib.shake_256(pre)
    def test(s):
        h = base.copy(); h.update(s)
        if h.digest(2) in heads:
            try:
                return zlib.decompress(bytes(a ^ b for a, b in zip(c, h.digest(len(c)))))[:200]
            except zlib.error:
                pass
    words = [b'', b'YES', b'NO', b'yes', b'no', b'true', b'false', b'SAFE', b'UNSAFE']
    for s in words + [b'%d' % i for i in range(LIMIT)]:
        r = test(s)
        if r: return seq, s, r
    return seq, None, None
if __name__ == '__main__':
    with Pool(20) as p:
        for seq, s, r in p.imap_unordered(run, range(2, 56)):
            if r: print('HIT', seq, s, r, flush=True)
    print('done')
