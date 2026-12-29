import os, glob as _glob
_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = _HERE
while not os.path.isfile(os.path.join(_REPO, "README.md")) and os.path.dirname(_REPO) != _REPO:
    _REPO = os.path.dirname(_REPO)
def _ch(rel):
    """Path inside another challenge folder of this repo (<Category>/<challenge>/...)."""
    name, _, rest = rel.partition("/")
    hit = _glob.glob(os.path.join(_REPO, "*", name))
    return os.path.join(hit[0] if hit else os.path.join(_REPO, name), *rest.split("/"))
import sys, os, json, glob, struct, traceback, importlib.util, importlib, base64

ROOT = os.path.dirname(os.path.abspath(__file__))
SOLVERS_PATH = _ch("Aster Meridian/solvers.py")

spec = importlib.util.spec_from_file_location("am_solvers", SOLVERS_PATH)
am_solvers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(am_solvers)
SOLVERS = am_solvers.SOLVERS
print("loaded", len(SOLVERS), "Aster Meridian solvers")

# secondary registry: Feral Circuit (title -> module name, solve(data) signature)
FC_DIR = _ch("Feral Circuit/solvers")
sys.path.insert(0, FC_DIR)
spec2 = importlib.util.spec_from_file_location("fc_run", _ch("Feral Circuit/run.py"))
try:
    fc_src = open(_ch("Feral Circuit/run.py")).read()
    import re
    m = re.search(r"REG\s*=\s*\{.*?\}", fc_src, re.S)
    FC_REG = eval(m.group(0).split('=',1)[1], {})
except Exception as e:
    print("FC REG load failed", e)
    FC_REG = {}
print("loaded", len(FC_REG), "Feral Circuit solver mappings")

import chain


def fc_build_data(observations):
    if len(observations) > 1:
        return {x['name']: (x['json'] if 'json' in x else base64.b64decode(x['base64'])) for x in observations}
    else:
        x = observations[0]
        return x['json'] if 'json' in x else base64.b64decode(x['base64'])


def load_previous(N):
    if N == 1:
        return open(os.path.join(ROOT, 'dispatch.txt')).read()
    files = sorted(glob.glob(os.path.join(ROOT, f'rec/a{N-1}_*.txt')),
                    key=lambda p: int(p.rsplit('_',1)[1].split('.')[0]))
    return '\n'.join(open(f).read().strip() for f in files)


def get_tasks(N, previous):
    pt = chain.decrypt(N, previous)
    assert pt[:4] == b'NRC4', pt[:20]
    pos = 4
    parts = []
    while pos + 4 <= len(pt):
        ln = struct.unpack('<I', pt[pos:pos+4])[0]
        pos += 4
        if pos + ln > len(pt):
            break
        parts.append(json.loads(pt[pos:pos+ln]))
        pos += ln
    return parts


def build_files(observations):
    files = {}
    for f in observations:
        files[f['name']] = f['json'] if 'json' in f else f
    return files


def run(N):
    previous = load_previous(N)
    tasks = get_tasks(N, previous)
    print(f"=== record {N}: {len(tasks)} task(s) ===")
    answers = []
    all_ok = True
    for k, j in enumerate(tasks):
        title = j['record']
        print(f"[{N}.{k}] {title}")
        afile = os.path.join(ROOT, f'rec/a{N}_{k}.txt')
        if os.path.exists(afile):
            ans = open(afile).read()
            print("   (cached) ->", ans[:120])
            answers.append(ans)
            continue
        fn = SOLVERS.get(title)
        fc_mod_name = FC_REG.get(title)
        if not fn and not fc_mod_name:
            print("   UNMAPPED. spec:", j['specification'][:500])
            print("   observations:", json.dumps(j['observations'])[:800])
            all_ok = False
            answers.append(None)
            continue
        try:
            if fn:
                files = build_files(j['observations'])
                ans = fn(files, j['specification'])
            else:
                mod = importlib.import_module(fc_mod_name)
                data = fc_build_data(j['observations'])
                ans = mod.solve(data)
            print("   ->", str(ans)[:200])
            os.makedirs(os.path.join(ROOT, 'rec'), exist_ok=True)
            with open(afile, 'w', newline='') as f:
                f.write(ans)
            answers.append(ans)
        except Exception as e:
            print("   ERROR:", e)
            traceback.print_exc()
            all_ok = False
            answers.append(None)
    return all_ok, answers


if __name__ == '__main__':
    N = int(sys.argv[1])
    ok, answers = run(N)
    print("ALL OK" if ok else "SOME UNSOLVED")
