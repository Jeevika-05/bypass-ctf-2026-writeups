#!/usr/bin/env python3
import sqlite3, json, zlib, hashlib, sys, collections
DB = sys.argv[1] if len(sys.argv) > 1 else "Quarantine_Ward_Six.sqlite"
con = sqlite3.connect(DB)
rows = con.execute("select id,generation,before,after,patch,crc from patient").fetchall()
commits = dict(con.execute("select id,terminal from commits").fetchall())
H = lambda cells: hashlib.sha256(json.dumps(cells, separators=(',', ':')).encode('ascii')).hexdigest()
ZERO = '0' * 64

by = collections.defaultdict(list)
for i, g, b, a, p, c in rows:
    by[i].append((g, b, a, p, c))

def apply(cells, patch):
    op = json.loads(patch)
    if op[0] == 'base':
        return list(op[1])
    cells = list(cells)
    cells[op[1]] += op[2]
    return cells

def solve_id(pid):
    recs = by[pid]
    term = commits[pid]
    results = []
    def walk(h, chain):
        if h == ZERO:
            results.append(list(reversed(chain)))
            return
        for r in recs:
            g, b, a, p, c = r
            if a != h or zlib.crc32(p.encode('utf-8')) != c:
                continue
            walk(b, chain + [r])
    walk(term, [])
    good = []
    for ch in results:
        cells = None
        ok = True
        for g, b, a, p, c in ch:
            try:
                cells = apply(cells, p)
            except Exception:
                ok = False; break
            if H(cells) != a:
                ok = False; break
        if ok:
            good.append((ch, cells))
    return results, good

final = []
for pid in sorted(commits):
    results, good = solve_id(pid)
    print(pid, 'chains', len(results), 'valid', len(good), good[0][1] if good else None)
    if len(good) != 1:
        print('  AMBIGUOUS/NONE', [[x[0] for x in g[0]] for g in good])
    final.append([pid, good[0][1]])

final.sort(key=lambda x: x[0])
token = hashlib.sha256(json.dumps(final, separators=(',', ':')).encode('ascii')).hexdigest()
print('TOKEN', token)

# ---- stage 2: sealed notes
import hmac, base64, struct
sn = json.loads(con.execute("select body from sealed_notes").fetchone()[0])
salt = bytes.fromhex(sn['salt'])
prev = token
for pg in sn['pages']:
    n = pg['number']
    body = base64.b64decode(pg['body'])
    key = hashlib.sha256(prev.encode('utf-8') + salt).digest()
    ks = b''
    c = 0
    while len(ks) < len(body):
        ks += hmac.new(key, struct.pack('>HI', n, c), hashlib.sha256).digest()
        c += 1
    pt = zlib.decompress(bytes(x ^ y for x, y in zip(body, ks)))
    okh = hashlib.sha256(pt).hexdigest() == pg['sha256']
    print('page', n, 'sha ok', okh, 'len', len(pt))
    if not okh:
        print('SHA MISMATCH'); break
    txt = pt.decode('utf-8')
    if n == len(sn['pages']):
        print('FINAL:', txt)
    else:
        print(txt[:300].replace('\n', ' | '))
        try:
            prev = json.loads(txt)['answer'] if txt.lstrip().startswith('{') and 'answer' in json.loads(txt) else None
        except Exception:
            prev = None
        if prev is None:
            print('need to determine canonical answer from above'); break
