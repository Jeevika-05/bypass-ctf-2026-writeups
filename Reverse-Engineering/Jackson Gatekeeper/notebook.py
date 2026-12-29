#!/usr/bin/env python3
"""Open notebook page N with the previous answer.
usage: python3 notebook.py Jackson_Gatekeeper.bin N "previous answer"   (N=1 takes the VM token)"""
import sys, hmac, hashlib, struct, base64, zlib
from parse import load

def open_page(book, n, prev):
    page = book['pages'][n - 1]
    key = hashlib.sha256(prev.encode() + bytes.fromhex(book['salt'])).digest()
    body = base64.b64decode(page['body'])
    stream = b''
    counter = 0
    while len(stream) < len(body):
        stream += hmac.new(key, struct.pack('>HI', n, counter), hashlib.sha256).digest()
        counter += 1
    raw = zlib.decompress(bytes(x ^ y for x, y in zip(body, stream)))
    assert hashlib.sha256(raw).hexdigest() == page['sha256'], 'checksum mismatch'
    return raw

if __name__ == '__main__':
    _, m, _ = load(sys.argv[1])
    raw = open_page(m['notebook'], int(sys.argv[2]), sys.argv[3])
    open('work/page%02d.txt' % int(sys.argv[2]), 'wb').write(raw)
    print(raw.decode('utf-8', 'replace'))
