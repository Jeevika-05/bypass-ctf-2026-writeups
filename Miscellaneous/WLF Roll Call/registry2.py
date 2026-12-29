"""Second-register records, solved with the title-keyed libraries in solvers2/ (reused from earlier
challenges); solvers2/<title>.py takes precedence."""
import base64, csv, hashlib, importlib.util, io, json, os, re, subprocess, sys, time, traceback
from pathlib import Path

here = Path(__file__).resolve().parent
LIB = here / 'solvers2'
for p in (LIB / 'feral', LIB):
    sys.path.insert(0, str(p))
from registry import REG
import aster, wlf, dah

CC = LIB / 'cc'
CCMAP = json.loads((CC / 'solvers' / 'map.json').read_text(encoding='utf-8'))


def slug(title):
    return re.sub(r'[^a-z0-9]+', '_', title.lower()).strip('_')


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
    local = LIB / f'{slug(title)}.py'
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
            return load(LIB / 'feral' / f'{REG[title]}.py').solve(data)
        yield 'feral', feral
    if title in dah.REG:
        yield 'dah', lambda: dah.REG[title](files, {'record': title, 'specification': text, 'observations': obs})
    if title in CCMAP:
        yield 'cordyceps', lambda: cordyceps(title, text, obs)


def sha_ok(answer, obs):
    want = [o['json']['answer_sha256'] for o in obs if isinstance(o.get('json'), dict) and 'answer_sha256' in o['json']]
    return not want or hashlib.sha256(answer.encode()).hexdigest() == want[0]


def solve_record(n, plain, rec):
    csv.field_size_limit(10**9)
    cases = list(csv.DictReader(io.StringIO(plain.decode('utf-8'))))
    answers = []
    for i, case in enumerate(cases):
        title, text, obs = case['name'], case['specification'], json.loads(case['observations'])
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
        if cache.exists():
            answers.append(cache.read_bytes().decode('utf-8'))
        else:
            print(f'--- record {n}[{i}] NO SOLVER: {title}\n{text}\n{case["observations"][:2500]}')
    return answers if len(answers) == len(cases) else None
