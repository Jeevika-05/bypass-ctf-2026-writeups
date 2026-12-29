import json, hashlib, copy
j = json.load(open('work/pages/p15.json'))['evidence'][0]['json']
fs = {k: bytearray.fromhex(v) for k, v in j['initial'].items()}
snaps = {}
for rec in sorted(j['journal'], key=lambda r: r[0]):
    op = rec[1]
    if op == 'checkpoint': snaps[rec[2]] = copy.deepcopy(fs)
    elif op == 'rollback': fs = copy.deepcopy(snaps[rec[2]])
    elif op == 'rename': fs[rec[3]] = fs.pop(rec[2])
    elif op == 'xor':
        _, _, n, off, hx = rec; m = bytes.fromhex(hx); assert len(m) == 7
        for i, b in enumerate(m): fs[n][off + i] ^= b
t = fs[j['target']].hex(); print(t, hashlib.sha256(t.encode()).hexdigest() == j['answer_sha256'])
open('work/pages/a15.txt', 'w').write(t)
