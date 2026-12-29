#!/usr/bin/env python3
"""Second register inside work/archive.txt: dispatch path, then 19 chained records.  python chain2.py
Cases are solved by solvers2/ (registry keyed on the record's kind/title)."""
import base64, hashlib, importlib.util, json, sys, time, zlib
from functools import lru_cache
from pathlib import Path

here = Path(__file__).resolve().parent
out = here / "work" / "rec2"
out.mkdir(parents=True, exist_ok=True)
lines = (here / "work" / "archive.txt").read_text(encoding="utf-8").strip().split("\n")
head = json.loads(lines[0])


def dispatch():
    """Max reward with cost <= budget, then lexicographically smallest node sequence."""
    layers, B = head["layers"], head["budget"]
    sys.setrecursionlimit(10000)

    @lru_cache(None)
    def f(i, u, b):
        if i == len(layers):
            return 0
        return max((r + f(i + 1, v, b - c) for a, v, c, r in layers[i] if a == u and c <= b), default=-10**9)

    u, b, text = 0, B, ""
    for i in range(len(layers)):
        best = f(i, u, b)
        u, c = min((v, c) for a, v, c, r in layers[i] if a == u and c <= b and r + f(i + 1, v, b - c) == best)
        b -= c
        text += head["glyphs"][i][u]
    return text


def open_record(n, previous):
    seq, blob = lines[n].split("|", 1)
    assert int(seq) == n
    ct = base64.b85decode(blob)
    seed = head["archive-record"]["domain"].encode("ascii") + n.to_bytes(4, "big") + previous
    return zlib.decompress(bytes(a ^ b for a, b in zip(ct, hashlib.shake_256(seed).digest(len(ct)))))


if __name__ == "__main__":
    first = dispatch()
    print("dispatch:", first)
    previous = first.encode()
    for n in range(1, len(lines)):
        plain = open_record(n, previous)  # raises if the previous answers were wrong
        (out / f"r{n}.json").write_bytes(plain)
        try:
            record = json.loads(plain)
        except ValueError:
            print("terminal:", plain.decode())
            break
        cache = out / f"a{n}.txt"
        if not cache.exists():
            spec = importlib.util.spec_from_file_location("reg", here / "solvers2" / "registry.py")
            reg = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(reg)
            answers = reg.solve_record(n, record)
            if answers is None:
                break
            cache.write_bytes("\n".join(answers).encode("utf-8"))
        previous = cache.read_bytes()
    else:
        print("terminal:", open_record(len(lines) - 1, previous))
