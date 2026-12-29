#!/usr/bin/env python3
"""Drive the Silver Lake register: solve a docket, hash its canonical JSON result into the key of
the next docket, decrypt, repeat.  python chain.py
Solver for docket n is solvers/d<n>.py with solve(record) -> JSON-serialisable result."""
import hashlib, importlib.util, json, sys, time
from pathlib import Path

here = Path(__file__).resolve().parent
pages = here / "work" / "pages"
pages.mkdir(parents=True, exist_ok=True)
data = json.loads((here / "Silver_Lake_Supply_Run.txt").read_text(encoding="utf-8"))


def canonical(obj):
    return json.dumps(obj, separators=(",", ":"), ensure_ascii=True).encode()


def decrypt(docket, result):
    key = hashlib.sha256(canonical(result)).digest()
    nonce = bytes.fromhex(docket["nonce"])
    ct = bytes.fromhex(docket["ciphertext"])
    stream = b"".join(hashlib.blake2s(nonce + i.to_bytes(4, "big"), key=key, digest_size=32).digest()
                      for i in range((len(ct) + 31) // 32))
    plain = bytes(a ^ b for a, b in zip(ct, stream))
    return plain if hashlib.sha256(plain).hexdigest() == docket["digest"] else None


def solver(n):
    path = here / "solvers" / f"d{n}.py"
    if not path.exists():
        return None
    spec = importlib.util.spec_from_file_location(f"d{n}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.solve


def main():
    record = data["first_docket"]
    dockets = data["remaining_dockets"]
    for i in range(len(dockets) + 1):
        n = i + 1
        (pages / f"p{n}.json").write_text(json.dumps(record, indent=1), encoding="utf-8")
        cache = pages / f"a{n}.json"
        if i == len(dockets):
            return
        if cache.exists():
            results = [json.loads(cache.read_text(encoding="utf-8"))]
        else:
            run = solver(n)
            if run is None:
                print(f"\ndocket {n}: no solver yet\n" + json.dumps(record)[:6000])
                return
            t = time.time()
            out = run(record)
            # a solver may return Candidates([...]) when the result layout is ambiguous
            results = out.options if hasattr(out, "options") else [out]
            print(f"docket {n} {record.get('record')!r}: solved in {time.time() - t:.1f}s", flush=True)
        for result in results:
            plain = decrypt(dockets[i], result)
            if plain is not None:
                break
        else:
            sys.exit(f"docket {n}: wrong result {str(results)[:600]}")
        if not cache.exists():
            cache.write_text(json.dumps(result), encoding="utf-8")
            with open(here / "NOTES.md", "a", encoding="utf-8") as log:
                log.write(f"\n### Docket {n}: {record.get('record')}\n- Why: needed for key of docket {n + 1}\n"
                          f"- Command / tool: python chain.py (solvers/d{n}.py)\n- Output: {json.dumps(result)[:200]}\n"
                          f"- Result: digest of docket {n + 1} matched\n- Mark: KEY\n")
        try:
            record = json.loads(plain)
        except ValueError:
            (pages / f"p{n + 1}.txt").write_bytes(plain)
            print("final token:", plain.decode())
            return


if __name__ == "__main__":
    main()
