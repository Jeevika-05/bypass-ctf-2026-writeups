import sys, zlib, hashlib, struct
sys.path.insert(0, '.'); import chain
prev = '\n'.join(open(f'work/rec/a16_{k}.txt').read() for k in range(2))
ct = chain.recs[16]
ks = hashlib.shake_256(b'QB' + struct.pack('>I', 17) + prev.encode()).digest(len(ct))
raw = bytes(a ^ b for a, b in zip(ct, ks))
try: pt = zlib.decompress(raw)
except Exception as e: pt = raw; print('not zlib', e)
print(pt)
open('work/flag_raw.txt', 'wb').write(pt)
