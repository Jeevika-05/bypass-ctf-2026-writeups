#!/usr/bin/env python3
"""Open the EC record chain in recovered.wav.  usage: python -E -P chain.py [seq]"""
import sys, json, struct, hashlib, zlib, os, re, base64, time, traceback, subprocess, importlib.util
from pathlib import Path
here = Path(__file__).resolve().parent
b = (here / 'recovered.wav').read_bytes()
ch, i = {}, 12
while i + 8 <= len(b):
    n = int.from_bytes(b[i+4:i+8], 'little')
    ch[b[i:i+4]] = b[i+8:i+8+n]
    i += 8 + n + (n & 1)
blobs, p, a = [], 0, ch[b'ecAR']
while p < len(a):
    n = int.from_bytes(a[p:p+4], 'big')
    blobs.append(a[p+4:p+4+n]); p += 4 + n


def open_record(seq, previous):
    blob = blobs[seq - 1]
    ks = hashlib.shake_256(b'EC' + struct.pack('>I', seq) + previous).digest(len(blob))
    return zlib.decompress(bytes(x ^ y for x, y in zip(blob, ks)))


def parse(plain):
    out, p = [], 4
    while p < len(plain):
        n = int.from_bytes(plain[p:p+4], 'little')
        out.append(json.loads(plain[p+4:p+4+n])); p += 4 + n
    return out



def slug(title):
    return re.sub(r'[^a-z0-9]+', '_', title.lower()).strip('_')


sys.path.insert(0, str(here / 'solvers' / 'feral'))
sys.path.insert(0, str(here / 'solvers'))
from registry import REG
import aster, wlf, dah

CC = here / 'solvers' / 'cc'
CCMAP = json.loads((CC / 'solvers' / 'map.json').read_text(encoding='utf-8'))
rec = here / 'work' / 'rec'


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def cordyceps(title, text, obs):
    pages = CC / 'work' / 'pages'
    pages.mkdir(parents=True, exist_ok=True)
    (pages / 'p1.json').write_text(json.dumps([{'name': title, 'specification': text, 'observations': obs}]), encoding='utf-8')
    out = pages / 'a1_0.txt'
    out.unlink(missing_ok=True)
    r = subprocess.run([sys.executable, str(CC / 'run_rec.py'), '1', '0', CCMAP[title], '560'], cwd=CC,
                       capture_output=True, text=True, timeout=580, env=dict(os.environ, PYTHONUTF8='1'))
    if not out.exists():
        raise RuntimeError((r.stdout + r.stderr)[-1500:])
    return out.read_bytes().replace(b'\r\n', b'\n').decode('utf-8')


def candidates(title, text, obs):
    files = {o['name']: o.get('json', o) for o in obs}
    local = here / 'solvers' / f'{slug(title)}.py'
    if local.exists():
        yield 'local', lambda: load(local).solve(files)
    if title in aster.SOLVERS:
        yield 'aster', lambda: aster.SOLVERS[title](files, text)
    if title in wlf.SOLVERS:
        yield 'wlf', lambda: wlf.SOLVERS[title](obs)
    if title in REG:
        def feral():
            get = lambda o: o['json'] if 'json' in o else base64.b64decode(o['base64'])
            data = {o['name']: get(o) for o in obs} if len(obs) > 1 else get(obs[0])
            return load(here / 'solvers' / 'feral' / f'{REG[title]}.py').solve(data)
        yield 'feral', feral
    if title in dah.REG:
        yield 'dah', lambda: dah.REG[title](files, {'record': title, 'specification': text, 'observations': obs})
    if title in CCMAP:
        yield 'cordyceps', lambda: cordyceps(title, text, obs)


def sha_ok(answer, obs):
    want = [o['json']['answer_sha256'] for o in obs if isinstance(o.get('json'), dict) and 'answer_sha256' in o['json']]
    return not want or hashlib.sha256(answer.encode()).hexdigest() == want[0]


def main():
    rec.mkdir(parents=True, exist_ok=True)
    previous = (here / 'work' / 'dispatch.txt').read_bytes()
    for n in range(1, len(blobs) + 1):
        plain = open_record(n, previous)  # raises if the previous answers were wrong
        (rec / f'r{n}.bin').write_bytes(plain)
        if plain[:4] != b'LNP3':
            print('terminal record', n, ':', plain.decode('utf-8', 'replace'))
            return
        answers = []
        for i, r in enumerate(parse(plain)):
            title, text, obs = r['record'], r['specification'], r['observations']
            cache = rec / f'a{n}_{i}.txt'
            if not cache.exists():
                for source, run in candidates(title, text, obs):
                    t = time.time()
                    try:
                        a = run()
                        if not sha_ok(a, obs):
                            print(f'  {source}: answer_sha256 mismatch on {title}')
                            continue
                        cache.write_bytes(a.encode('utf-8'))
                    except Exception:
                        print(f'  {source} failed on {title}: {traceback.format_exc(limit=-2)}')
                        continue
                    print(f'record {n}[{i}] {title}: solved by {source} in {time.time() - t:.1f}s', flush=True)
                    break
            if not cache.exists():
                print(f'record {n}[{i}]: NO SOLVER for {title!r}')
                continue
            answers.append(cache.read_bytes())
        if len(answers) != len(parse(plain)):
            raise SystemExit(f'record {n}: unsolved puzzle(s)')
        previous = b'\n'.join(answers)


if __name__ == '__main__':
    main()
