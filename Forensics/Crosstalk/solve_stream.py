#!/usr/bin/env python3
# crosstalk: try repeating-XOR and DJB stream ciphers (Salsa20 / original ChaCha)
import zlib, gzip, struct, hashlib
blob = open("dump.bin", "rb").read()
low = bytes.fromhex('3285e642a1affbbb46ffa9749cebe34a')
hi  = b'USE_THE_LOW_IDS!'
MAG = {b'PK\x03\x04':'zip', b'\x89PNG':'png', b'\x1f\x8b':'gzip', b'BZh':'bz2',
       b'\xfd7zXZ':'xz', b'%PDF':'pdf', b'GIF8':'gif', b'\x78\x9c':'zlib', b'\x78\x01':'zlib'}

def tries(b):
    out = [('raw', b)]
    for n, fn in [('zlib', lambda x: zlib.decompress(x)),
                  ('gz', lambda x: gzip.decompress(x)),
                  ('rawinf', lambda x: zlib.decompressobj(-15).decompress(x))]:
        try: out.append((n, fn(b)))
        except Exception: pass
    return out

def scan(label, pt):
    for tag, o in tries(pt):
        s = o.decode('latin1'); sl = s.lower()
        if 'bypass' in sl or 'flag{' in sl:
            i = sl.find('bypass'); i = i if i >= 0 else sl.find('flag{')
            print("*** HIT", label, tag, repr(o[i:i+90])); return True
        for m, nm in MAG.items():
            if o.startswith(m): print("  MAGIC", nm, label, tag)
        pr = sum(32 <= c < 127 for c in o) / max(1, len(o))
        if tag != 'raw' and pr > 0.9 and len(o) > 8:
            print("  printable", label, tag, repr(o[:80]))
    return False

# repeating XOR
for kn, k in [('low', low), ('hi', hi), ('sha256low', hashlib.sha256(low).digest())]:
    x = bytes(c ^ k[i % len(k)] for i, c in enumerate(blob))
    scan(f'xor/{kn}', x)

# ---- Salsa20 / ChaCha20 (DJB) ----
def rotl(v, c): return ((v << c) & 0xffffffff) | (v >> (32 - c))

def salsa20_block(key, nonce, counter):
    c = b"expand 32-byte k"
    st = list(struct.unpack('<4I', c[0:16])[:1]) # placeholder
    k = struct.unpack('<8I', key)
    n = struct.unpack('<2I', nonce)
    cc = struct.unpack('<2I', struct.pack('<Q', counter))
    x = [struct.unpack('<I', c[0:4])[0], k[0], k[1], k[2], k[3],
         struct.unpack('<I', c[4:8])[0], n[0], n[1], cc[0], cc[1],
         struct.unpack('<I', c[8:12])[0], k[4], k[5], k[6], k[7],
         struct.unpack('<I', c[12:16])[0]]
    z = x[:]
    def qr(a, b, cc_, d):
        z[b] ^= rotl((z[a] + z[d]) & 0xffffffff, 7)
        z[cc_] ^= rotl((z[b] + z[a]) & 0xffffffff, 9)
        z[d] ^= rotl((z[cc_] + z[b]) & 0xffffffff, 13)
        z[a] ^= rotl((z[d] + z[cc_]) & 0xffffffff, 18)
    for _ in range(10):
        qr(0,4,8,12); qr(5,9,13,1); qr(10,14,2,6); qr(15,3,7,11)
        qr(0,1,2,3); qr(5,6,7,4); qr(10,11,8,9); qr(15,12,13,14)
    return struct.pack('<16I', *[(z[i] + x[i]) & 0xffffffff for i in range(16)])

def chacha20_block(key, nonce, counter):  # DJB: 8-byte nonce, 8-byte counter
    c = b"expand 32-byte k"
    k = struct.unpack('<8I', key)
    n = struct.unpack('<2I', nonce)
    cc = struct.unpack('<2I', struct.pack('<Q', counter))
    x = [struct.unpack('<I', c[0:4])[0], struct.unpack('<I', c[4:8])[0],
         struct.unpack('<I', c[8:12])[0], struct.unpack('<I', c[12:16])[0],
         k[0], k[1], k[2], k[3], k[4], k[5], k[6], k[7],
         cc[0], cc[1], n[0], n[1]]
    z = x[:]
    def qr(a, b, cc_, d):
        z[a] = (z[a] + z[b]) & 0xffffffff; z[d] ^= z[a]; z[d] = rotl(z[d], 16)
        z[cc_] = (z[cc_] + z[d]) & 0xffffffff; z[b] ^= z[cc_]; z[b] = rotl(z[b], 12)
        z[a] = (z[a] + z[b]) & 0xffffffff; z[d] ^= z[a]; z[d] = rotl(z[d], 8)
        z[cc_] = (z[cc_] + z[d]) & 0xffffffff; z[b] ^= z[cc_]; z[b] = rotl(z[b], 7)
    for _ in range(10):
        qr(0,4,8,12); qr(1,5,9,13); qr(2,6,10,14); qr(3,7,11,15)
        qr(0,5,10,15); qr(1,6,11,12); qr(2,7,8,13); qr(3,4,9,14)
    return struct.pack('<16I', *[(z[i] + x[i]) & 0xffffffff for i in range(16)])

def stream(blockfn, key, nonce, data):
    out = bytearray(); ctr = 0
    while len(out) < len(data):
        ks = blockfn(key, nonce, ctr); ctr += 1
        for b in ks:
            out.append(b)
            if len(out) >= len(data): break
    return bytes(a ^ b for a, b in zip(data, out))

keys32 = {'lowdup': low+low, 'low+hi': low+hi, 'hi+low': hi+low,
          'hexstr': b'3285e642a1affbbb46ffa9749cebe34a',
          'sha256low': hashlib.sha256(low).digest()}
nonces = {'zero': b'\x00'*8, 'low8': low[:8], 'hi8': hi[:8], 'blob8': blob[:8]}
for kn, k in keys32.items():
    for nn, n in nonces.items():
        for name, fn in [('salsa20', salsa20_block), ('chacha-djb', chacha20_block)]:
            for ln, ct in [('whole', blob), ('split', blob[8:]), ('split16', blob[16:])]:
                scan(f'{name}/{kn}/n={nn}/{ln}', stream(fn, k, n, ct))
print("done")
