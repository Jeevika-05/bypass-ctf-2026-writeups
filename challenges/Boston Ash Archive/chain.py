#!/usr/bin/env python3
"""Drive the Boston Ash PLR4 record chain: open record n, solve its puzzles, use the answers as the
key of record n+1.  python -E -P chain.py

Solver sources, tried in this order: solvers/<title>.py (written for this challenge), then the
libraries re-used from earlier challenges: solvers/aster.py, solvers/wlf.py, solvers/feral/."""
import base64, importlib.util, json, os, re, subprocess, sys, time, traceback
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))  # -P drops the script folder
sys.path.insert(0, str(here / "solvers" / "feral"))
sys.path.insert(0, str(here / "solvers"))
import records
from registry import REG
import aster, wlf

rec = here / "work" / "rec"


def slug(title):
    return re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CC = here / "solvers" / "cc"
CCMAP = json.loads((CC / "solvers" / "map.json").read_text(encoding="utf-8"))


def cordyceps(title, text, obs):
    """Run a solver of the Cordyceps library through its own adapter (run_rec.py)."""
    pages = CC / "work" / "pages"
    (pages / "p1.json").write_text(json.dumps([{"name": title, "specification": text, "observations": obs}]),
                                   encoding="utf-8")
    out = pages / "a1_0.txt"
    out.unlink(missing_ok=True)
    env = dict(os.environ, PYTHONUTF8="1")
    r = subprocess.run([sys.executable, str(CC / "run_rec.py"), "1", "0", CCMAP[title], "560"], cwd=CC,
                       capture_output=True, text=True, timeout=580, env=env)
    if not out.exists():
        raise RuntimeError((r.stdout + r.stderr)[-1500:])
    return out.read_bytes().replace(b"\r\n", b"\n").decode("utf-8")


def candidates(title, text, obs):
    files = {o["name"]: o.get("json", o) for o in obs}
    local = here / "solvers" / f"{slug(title)}.py"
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
            return load(here / "solvers" / "feral" / f"{REG[title]}.py").solve(data)
        yield "feral", feral
    if title in CCMAP:
        yield "cordyceps", lambda: cordyceps(title, text, obs)


def observations(files):
    out = []
    for name, data in files.items():
        try:
            out.append({"name": name, "json": json.loads(data)})
        except ValueError:
            out.append({"name": name, "base64": base64.b64encode(data).decode()})
    return out


def main():
    previous = records.dispatch
    for n in range(1, len(records.PK) + 1):
        plain = records.decrypt(n, previous)  # raises if the previous answers were wrong
        (rec / f"r{n}.bin").write_bytes(plain)
        if not plain.startswith(b"PLR4"):
            print(f"record {n} (no puzzle):", plain.decode("utf-8", "replace"))
            return
        answers, missing = [], []
        for i, (header, files) in enumerate(records.parse(plain)):
            title, text, obs = header["record"], header["specification"], observations(files)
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
                answers.append(cache.read_bytes())
            else:
                missing.append(f"[{i}] {title}")
        if missing:
            raise SystemExit(f"record {n}: no working solver for {missing}")
        previous = b"\n".join(answers)
        (rec / f"a{n}.txt").write_bytes(previous)


if __name__ == "__main__":
    main()
