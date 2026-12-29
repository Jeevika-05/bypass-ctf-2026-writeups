"""Solve the cases of one record.  Sources, in order: solvers2/<title>.py (written for this
challenge), then the libraries re-used from earlier challenges in solvers2/lib/."""
import base64, importlib.util, json, os, re, subprocess, sys, time, traceback
from pathlib import Path

here = Path(__file__).resolve().parent
LIB = here / "lib"
for p in (LIB, LIB / "feral"):
    sys.path.insert(0, str(p))
import aster, wlf

CC = LIB / "cc"
CCMAP = json.loads((CC / "solvers" / "map.json").read_text(encoding="utf-8"))
rec = here.parent / "work" / "rec2"


def slug(title):
    return re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


REG = load(LIB / "registry.py").REG


def cordyceps(title, text, obs):
    pages = CC / "work" / "pages"
    pages.mkdir(parents=True, exist_ok=True)
    (pages / "p1.json").write_text(json.dumps([{"name": title, "specification": text, "observations": obs}]),
                                   encoding="utf-8")
    out = pages / "a1_0.txt"
    out.write_bytes(b"")
    r = subprocess.run([sys.executable, str(CC / "run_rec.py"), "1", "0", CCMAP[title], "560"], cwd=CC,
                       capture_output=True, text=True, timeout=580, env=dict(os.environ, PYTHONUTF8="1"))
    if not out.stat().st_size:
        raise RuntimeError((r.stdout + r.stderr)[-1500:])
    return out.read_bytes().replace(b"\r\n", b"\n").decode("utf-8")


def candidates(title, text, obs):
    files = {o["name"]: o.get("json", o) for o in obs}
    local = here / f"{slug(title)}.py"
    if local.exists():
        yield "local", lambda: load(local).solve(files)
    if title in aster.SOLVERS:
        yield "aster", lambda: aster.SOLVERS[title](files, text)
    if title in wlf.SOLVERS:
        yield "wlf", lambda: wlf.SOLVERS[title](obs)
    if title in REG:
        def feral():
            get = lambda o: o["json"] if "json" in o else base64.b64decode(o["base64"])
            data = {o["name"]: get(o) for o in obs} if len(obs) > 1 else get(obs[0])
            return load(LIB / "feral" / f"{REG[title]}.py").solve(data)
        yield "feral", feral
    if title in CCMAP:
        yield "cordyceps", lambda: cordyceps(title, text, obs)


def solve_record(n, record):
    answers, missing = [], []
    for i, case in enumerate(record["cases"]):
        title, text, obs = case["record"], case["specification"], case["observations"]
        cache = rec / f"a{n}_{i}.txt"
        if not cache.exists():
            for source, run in candidates(title, text, obs):
                t = time.time()
                try:
                    cache.write_bytes(run().encode("utf-8"))
                except Exception:
                    print(f"  {source} failed on {title}: {traceback.format_exc(limit=-2)}")
                    continue
                print(f"record {n}[{i}] {title}: solved by {source} in {time.time() - t:.1f}s", flush=True)
                break
        if cache.exists():
            answers.append(cache.read_bytes().decode("utf-8"))
        else:
            missing.append(f"[{i}] {title}")
            print(f"--- record {n}[{i}] {title}\n{text}\n{json.dumps(obs)[:2500]}")
    if missing:
        print(f"record {n}: no working solver for {missing}")
        return None
    return answers
