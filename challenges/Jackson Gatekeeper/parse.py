#!/usr/bin/env python3
"""Split the JGATE4 firmware into manifest + raw program bytes."""
import sys, json, struct
def load(path):
    d = open(path, 'rb').read()
    i = d.index(b'{')
    obj, end = json.JSONDecoder().raw_decode(d[i:].decode('latin1'))
    return d[:i], obj, d[i+end:]
if __name__ == '__main__':
    head, m, tail = load(sys.argv[1])
    print('head', head.hex(), 'tail len', len(tail))
    for k, v in m.items():
        if k not in ('modules', 'notebook'):
            print(k, ':', json.dumps(v))
    print('notebook pages', len(m['notebook']['pages']), [p['number'] for p in m['notebook']['pages']])
    print('notebook keys', list(m['notebook']), [list(p) for p in m['notebook']['pages'][:2]])
    for mod in m['modules']:
        print('module', mod['module'], 'keys', list(mod), 'ncal', len(mod['calibration']),
              'opcodes', len({c['word'][0] for c in mod['calibration']}))
    print(tail[:120].hex())
