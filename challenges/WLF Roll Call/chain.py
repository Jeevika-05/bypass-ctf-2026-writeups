#!/usr/bin/env python3
"""WLF Roll Call: walk the encrypted record chain.  usage: python chain.py [WLF_Roll_Call.csv]
Each page key = SHA256(canonical JSON of the previous record's solved result)."""
import csv, json, sys, hashlib, struct
from pathlib import Path
here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
import puzzles

csv.field_size_limit(10**9)
rows = list(csv.DictReader(open(sys.argv[1] if len(sys.argv) > 1 else here / 'WLF_Roll_Call.csv', encoding='utf-8')))
work = here / 'work' / 'rec'
work.mkdir(parents=True, exist_ok=True)


def canon(x):
    return json.dumps(x, separators=(',', ':'), ensure_ascii=True).encode()


def stream(key, nonce, n):
    out = b''.join(hashlib.blake2b(nonce + struct.pack('>I', c), key=key, digest_size=32).digest()
                   for c in range((n + 31) // 32))
    return out[:n]


def main():
    first = json.loads(next(r for r in rows if r['type'] == 'district')['data'])
    sealed = sorted((json.loads(r['data']) for r in rows if r['type'] == 'sealed'), key=lambda d: d['number'])
    record = first
    for n in range(len(sealed) + 1):
        cache = work / f'a{n + 1}.json'
        if cache.exists():
            result = json.loads(cache.read_text(encoding='utf-8'))
        else:
            result = puzzles.solve(record)
            if result is None:
                print('UNSOLVED record', n + 1)
                print(json.dumps(record)[:4000])
                return
            cache.write_bytes(canon(result))
        if n == len(sealed):
            break
        page = sealed[n]
        ct = bytes.fromhex(page['ciphertext'])
        plain = bytes(a ^ b for a, b in zip(ct, stream(hashlib.sha256(canon(result)).digest(), bytes.fromhex(page['nonce']), len(ct))))
        if hashlib.sha256(plain).hexdigest() != page['digest']:
            cache.unlink()
            print(f'record {n + 1}: answer is wrong (digest mismatch)')
            print(json.dumps(record)[:4000])
            return
        (work / f'r{page["number"]}.bin').write_bytes(plain)
        try:
            record = json.loads(plain)
        except ValueError:
            print('terminal page', page['number'], ':', plain.decode('ascii', 'replace'))
            return


if __name__ == '__main__':
    main()
