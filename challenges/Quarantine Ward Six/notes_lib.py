import sqlite3, json, hmac, hashlib, base64, struct, zlib
def load(db="work/Quarantine_Ward_Six.sqlite"):
    return json.loads(sqlite3.connect(db).execute("select body from sealed_notes").fetchone()[0])
def decrypt(sn, n, prev, salt_mode='hex'):
    pg = sn['pages'][n-1]; assert pg['number'] == n
    salt = bytes.fromhex(sn['salt']) if salt_mode == 'hex' else sn['salt'].encode()
    body = base64.b64decode(pg['body'])
    key = hashlib.sha256(prev.encode('utf-8') + salt).digest()
    ks = b''; c = 0
    while len(ks) < len(body):
        ks += hmac.new(key, struct.pack('>HI', n, c), hashlib.sha256).digest(); c += 1
    pt = zlib.decompress(bytes(a ^ b for a, b in zip(body, ks)))
    assert hashlib.sha256(pt).hexdigest() == pg['sha256'], 'sha mismatch'
    return pt.decode('utf-8')
