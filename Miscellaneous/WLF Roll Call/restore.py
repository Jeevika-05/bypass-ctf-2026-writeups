#!/usr/bin/env python3
"""Open the archive row with the token from the last record page.  usage: python restore.py [FILE.csv]"""
import base64, csv, hashlib, hmac, json, struct, sys, zlib
from pathlib import Path

here = Path(__file__).resolve().parent
csv.field_size_limit(10**9)
rows = list(csv.DictReader(open(sys.argv[1] if len(sys.argv) > 1 else here / 'WLF_Roll_Call.csv', encoding='utf-8')))
token = (here / 'work' / 'rec' / 'r36.bin').read_bytes()
meta = json.loads(next(r for r in rows if r['type'] == 'archive')['data'])
blob = base64.b64decode(''.join(r['data'] for r in sorted((r for r in rows if r['type'] == 'archive_data'), key=lambda r: int(r['number']))))
key, nonce = hashlib.sha256(token).digest(), bytes.fromhex(meta['nonce'])
stream = b''.join(hmac.new(key, nonce + struct.pack('>I', c), 'sha256').digest() for c in range((len(blob) + 31) // 32))
plain = zlib.decompress(bytes(a ^ b for a, b in zip(blob, stream)))
assert hashlib.sha256(plain).hexdigest() == meta['sha256'] and len(plain) == meta['bytes']
(here / 'work' / 'archive.csv').write_bytes(plain)
print('restored work/archive.csv', len(plain), 'bytes')
