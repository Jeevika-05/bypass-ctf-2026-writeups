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
import sys, os, json, importlib.util, importlib, base64, re, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
import wchain

SOLVERS_PATH = _ch("Aster Meridian/solvers.py")
spec = importlib.util.spec_from_file_location("am_solvers", SOLVERS_PATH)
am_solvers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(am_solvers)
SOLVERS = am_solvers.SOLVERS
print("loaded", len(SOLVERS), "Aster Meridian solvers")

FC_DIR = _ch("Feral Circuit/solvers")
sys.path.insert(0, FC_DIR)
fc_src = open(_ch("Feral Circuit/run.py")).read()
m = re.search(r"REG\s*=\s*\{.*?\}", fc_src, re.S)
FC_REG = eval(m.group(0).split('=', 1)[1], {})
print("loaded", len(FC_REG), "Feral Circuit solver mappings")

# local, Winter-Protocol-specific solvers for titles not found anywhere else
import s_obliquedatum
import s_sparsequad
import s_lineofsight
import s_anisotropic
import s_roadtime


def _oblique_wrapper(j):
    files = {f['name']: f['json'] for f in j['observations']}
    return s_obliquedatum.solve(files)


def _sparsequad_wrapper(j):
    files = {f['name']: f['json'] for f in j['observations']}
    return s_sparsequad.solve(files['observations.json'])


def _lineofsight_wrapper(j):
    files = {f['name']: f['json'] for f in j['observations']}
    return s_lineofsight.solve(files['observations.json'])


def _anisotropic_wrapper(j):
    files = {f['name']: f['json'] for f in j['observations']}
    return s_anisotropic.solve(files['observations.json'])


def _roadtime_wrapper(j):
    files = {f['name']: f['json'] for f in j['observations']}
    return s_roadtime.solve(files['observations.json'])


LOCAL_SOLVERS = {
    'Oblique Datum': _oblique_wrapper,
    'Sparse Quadratic Instrument': _sparsequad_wrapper,
    'Line of Sight': _lineofsight_wrapper,
    'Anisotropic Survey': _anisotropic_wrapper,
    'Road Time Audit': _roadtime_wrapper,
}


def fc_build_data(observations):
    if len(observations) > 1:
        return {x['name']: (x['json'] if 'json' in x else base64.b64decode(x['base64'])) for x in observations}
    else:
        x = observations[0]
        return x['json'] if 'json' in x else base64.b64decode(x['base64'])


def build_files(observations):
    return {f['name']: (f['json'] if 'json' in f else f) for f in observations}


def get_record(N):
    rfile = os.path.join(HERE, f'r{N}.json')
    if os.path.exists(rfile):
        return json.load(open(rfile, 'rb' if False else 'r'))
    previous = wchain.load_prev_answers(N - 1)
    pt = wchain.decrypt(N, previous)
    open(rfile, 'wb').write(pt)
    return json.loads(pt)


def run(N):
    rec = get_record(N)
    cases = rec['cases']
    print(f"=== record {N}: {len(cases)} case(s) ===")
    answers = []
    all_ok = True
    for k, j in enumerate(cases):
        title = j['record']
        print(f"[{N}.{k}] {title}")
        afile = os.path.join(HERE, f'a{N}.json')
        fn = SOLVERS.get(title)
        fc_mod_name = FC_REG.get(title)
        local_fn = LOCAL_SOLVERS.get(title)
        if not fn and not fc_mod_name and not local_fn:
            print("   UNMAPPED. spec:", j['specification'][:600])
            print("   observations:", json.dumps(j['observations'])[:1000])
            all_ok = False
            answers.append(None)
            continue
        try:
            if local_fn:
                ans = local_fn(j)
            elif fn:
                files = build_files(j['observations'])
                ans = fn(files, j['specification'])
            else:
                mod = importlib.import_module(fc_mod_name)
                data = fc_build_data(j['observations'])
                ans = mod.solve(data)
            print("   ->", str(ans)[:200])
            answers.append(ans)
        except Exception as e:
            print("   ERROR:", e)
            traceback.print_exc()
            all_ok = False
            answers.append(None)
    if all_ok:
        with open(os.path.join(HERE, f'a{N}.json'), 'w') as f:
            json.dump(answers, f)
    return all_ok, answers


if __name__ == '__main__':
    N = int(sys.argv[1])
    ok, answers = run(N)
    print("ALL OK" if ok else "SOME UNSOLVED")
