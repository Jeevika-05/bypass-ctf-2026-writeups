#!/usr/bin/env python3
"""Second register inside work/archive.csv: Sudoku dispatch phrase, then 19 chained records.
usage: python chain2.py   (run restore.py first)"""
import base64, csv, hashlib, io, json, struct, sys, zlib
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import puzzles, registry2

csv.field_size_limit(10**9)
rows = list(csv.DictReader(open(here / 'work' / 'archive.csv', encoding='utf-8')))
control = json.loads(next(r for r in rows if r['type'] == 'control')['value'])
out = here / 'work' / 'rec2'
out.mkdir(parents=True, exist_ok=True)


def dispatch():
    grid = [r['value'] for r in sorted((r for r in rows if r['type'] == 'grid'), key=lambda r: int(r['index']))]
    givens = [[r, c, int(ch)] for r, line in enumerate(grid) for c, ch in enumerate(line) if ch != '0']
    boxes = [[(r + y, c + x) for y in range(3) for x in range(3)] for r in (0, 3, 6) for c in (0, 3, 6)]
    dom, cons = puzzles.latin(9, range(1, 10), boxes)
    for r, c, v in givens:
        dom[r, c] = {v}
    sol = puzzles.unique(dom, cons)
    text = ''
    for g in sorted((r for r in rows if r['type'] == 'glyph'), key=lambda r: int(r['index'])):
        r, c, symbols = json.loads(g['value'])
        text += symbols[sol[r, c] - 1]
    return text


def blobs():
    parts = {}
    for r in rows:
        if r['type'] == 'archive':
            seq, part, total = map(int, r['index'].split(':'))
            parts.setdefault(seq, [None] * total)[part] = r['value']
    return {s: base64.b64decode(''.join(p)) for s, p in parts.items()}


def main():
    first = dispatch()
    print('dispatch:', first)
    previous = first.encode()
    for n, blob in sorted(blobs().items()):
        seed = control['domain'].encode() + struct.pack('>I', n) + previous
        plain = zlib.decompress(bytes(a ^ b for a, b in zip(blob, hashlib.shake_256(seed).digest(len(blob)))))
        (out / f'r{n}.bin').write_bytes(plain)
        if not plain.startswith(b'record,'):
            print('terminal record', n, ':', plain.decode('utf-8', 'replace'))
            return
        cache = out / f'a{n}.txt'
        if not cache.exists():
            answers = registry2.solve_record(n, plain, out)
            if answers is None:
                return
            cache.write_bytes('\n'.join(answers).encode('utf-8'))
        previous = cache.read_bytes()


if __name__ == '__main__':
    main()
