"""Note 7: recover modulus and point relabelling, then the note-1 technique on the mirror rows."""
import importlib.util, itertools, os

_spec = importlib.util.spec_from_file_location("p01_shared", os.path.join(os.path.dirname(__file__), "p01.py"))
pair = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pair)


def solve(page):
    ev = {e["name"]: e["json"] for e in page["evidence"]}
    bench, mirrors = ev["bench.json"], ev["mirrors.json"]
    lo, hi = bench["prime_interval"]
    tests, faults = bench["register_tests"], bench["register_faults"]
    primes = [p for p in range(lo, hi + 1) if all(p % d for d in range(2, int(p ** .5) + 1))
              and sum((a * b + c) % p == r for a, b, c, r in tests) == len(tests) - faults]
    assert len(primes) == 1, primes
    p = primes[0]
    cal = bench["tag_calibration"]
    lines = set()
    for (x1, t1), (x2, t2) in itertools.combinations(cal, 2):
        if (x1 - x2) % p:
            gain = (t1 - t2) * pow(x1 - x2, -1, p) % p
            bias = (t1 - gain * x1) % p
            if sum((gain * x + bias) % p == t for x, t in cal) == len(cal) - bench["tag_faults"]:
                lines.add((gain, bias))
    assert len(lines) == 1, lines
    gain, bias = lines.pop()
    back = pow(gain, -1, p)
    rows = [{"x": (r["tag"] - bias) * back % p, "unordered_pair": r["pair"]} for r in mirrors["rows"]]
    inner = {"evidence": [{"json": {"modulus": p, "degree_each": mirrors["degree"],
                                    "bad_pairs": mirrors["corrupted_pairs"], "rows": rows}}]}
    return "%d,%d,%d|%s" % (p, gain, bias, pair.solve(inner))
