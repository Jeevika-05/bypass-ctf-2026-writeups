import hashlib
import struct
import zlib
import pickle
import sys

records = pickle.load(open('narc_records.pkl', 'rb'))
DOMAIN = b'NR'


def keystream(seq, previous, n):
    seed = DOMAIN + struct.pack('>I', seq) + previous.encode()
    return hashlib.shake_256(seed).digest(n)


def decrypt(seq, previous):
    ct = records[seq - 1]
    ks = keystream(seq, previous, len(ct))
    pt = bytes(a ^ b for a, b in zip(ct, ks))
    return zlib.decompress(pt)


if __name__ == '__main__':
    seq = int(sys.argv[1])
    previous = open(sys.argv[2]).read() if len(sys.argv) > 2 else open('dispatch.txt').read()
    pt = decrypt(seq, previous)
    print(len(pt), pt[:300])
    open(f'rec{seq}.bin', 'wb').write(pt)
