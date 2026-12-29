#!/usr/bin/env python3
"""Drive the CVM4 record chain: open record n, solve every SPEC/DATA pair, use the answers as the
key of record n+1.  python -E -P chain.py   (run solve.py first; it writes dispatch.bin and arcv.bin)

Solver sources, tried in this order: solvers/<title>.py (written for this challenge), then the
libraries re-used from earlier challenges in solvers/lib/."""
import base64, hashlib, importlib.util, json, os, re, struct, subprocess, sys, time, traceback, zlib
from pathlib import Path

here = Path(__file__).resolve().parent
LOCAL = here / "solvers"
LIB = LOCAL / "lib"
for p in (here, LOCAL, LIB, LIB / "feral"):
    sys.path.insert(0, str(p))  # -P drops the script folder
import aster, wlf

CC = LIB / "cc"
CCMAP = json.loads((CC / "solvers" / "map.json").read_text(encoding="utf-8"))
rec = here / "work" / "rec"
rec.mkdir(parents=True, exist_ok=True)


def slug(title):
    return re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


REG = load(LIB / "registry.py").REG


def cordyceps(title, text, obs):
    """Run a solver of the Cordyceps library through its own adapter (run_rec.py)."""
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
    local = LOCAL / f"{slug(title)}.py"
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


def articles(plain):
    assert plain[:4] == b"CVM4", plain[:200]
    o, out = 4, []
    while o < len(plain):
        tag, n = plain[o:o+4], struct.unpack(">I", plain[o+4:o+8])[0]
        body = plain[o+8:o+8+n]
        o += 8 + n
        if tag == b"SPEC":
            title, _, text = body.decode("utf-8").partition("\n")
            out.append([title, text, None])
        elif tag == b"DATA":
            out[-1][2] = json.loads(body)
        else:
            raise ValueError("unknown TLV %r" % tag)
    return out


def main():
    previous = (here / "work" / "dispatch.bin").read_bytes()
    blob = (here / "work" / "arcv.bin").read_bytes()
    packets, o = [], 0
    while o < len(blob):
        n = struct.unpack(">I", blob[o:o+4])[0]
        packets.append(blob[o+4:o+4+n])
        o += 4 + n
    for n, ct in enumerate(packets, 1):
        ks = hashlib.shake_256(b"CR" + struct.pack(">I", n) + previous).digest(len(ct))
        plain = zlib.decompress(bytes(a ^ b for a, b in zip(ct, ks)))  # raises if the answers were wrong
        (rec / f"r{n}.bin").write_bytes(plain)
        if plain[:4] != b"CVM4":
            print(f"record {n} (terminal):", plain.decode("utf-8", "replace"))
            return
        answers, missing = [], []
        for i, (title, text, obs) in enumerate(articles(plain)):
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
                print(f"--- record {n}[{i}] {title}\n{text}\n{json.dumps(obs)[:2500]}")
        if missing:
            raise SystemExit(f"record {n}: no working solver for {missing}")
        previous = b"\n".join(answers)


if __name__ == "__main__":
    main()
