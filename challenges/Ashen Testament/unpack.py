"""Decrypt one stage with the previous stage's answers and write its records to work/sNN/rK/.
usage: unpack.py IMAGE SEQ PREVIOUS_FILE   (answers, one per line, LF joined, no trailing LF)"""
import sys, os, json, struct
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'stages.py')).read().split("if __name__")[0])
seq = int(sys.argv[2])
b = decrypt(seq, open(sys.argv[3], 'rb').read().decode())
o, k = 4, 0
if b[:4] != b'PLR4':
    print('TERMINAL:', b); sys.exit()
while o < len(b):
    hl, fc = struct.unpack('>II', b[o:o+8]); o += 8
    h = json.loads(b[o:o+hl]); o += hl; k += 1
    base = f'work/s{seq:02d}/r{k}'
    print('#####', base, json.dumps({x: h[x] for x in h if x not in ('record', 'specification')}))
    print('RECORD:', h.get('record')); print(ascii(h.get('specification', ''))[1:-1].replace('\\n', '\n'))
    os.makedirs(base, exist_ok=True)
    open(base + '/header.json', 'w', encoding='utf-8').write(json.dumps(h, indent=1))
    names = []
    for _ in range(fc):
        nl, sz = struct.unpack('>HI', b[o:o+6]); o += 6
        name = b[o:o+nl].decode(); o += nl
        assert '..' not in name and not name.startswith('/')
        p = os.path.join(base, name); os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'wb').write(b[o:o+sz]); o += sz; names.append((name, sz))
    print('files:', names[:8], '...' if len(names) > 8 else '', len(names))
