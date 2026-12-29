"""Note 17: affine map on 32 bits learnt from probes with sparse false bits, then inverted."""
import hashlib, importlib.util, os, random

_spec = importlib.util.spec_from_file_location("p06_shared", os.path.join(os.path.dirname(__file__), "p06.py"))
gf2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gf2)


def solve(page):
    d = page["evidence"][0]["json"]
    w, probes = 32, d["probes"]
    rng = random.Random(1)
    models = []
    for bit in range(w):
        rows = [x | 1 << w | (y >> bit & 1) << (w + 1) for x, y in probes]
        best = (len(rows), 0)
        for _ in range(20000):
            s = gf2.solve_gf2(rng.sample(rows, w + 3), w + 1)
            if s is None:
                continue
            e = sum(bin(r & ((2 << w) - 1) & s).count("1") & 1 != r >> (w + 1) for r in rows)
            if e < best[0]:
                best = (e, s)
            if best[0] <= 17:
                break
        assert best[0] <= 17, (bit, best[0])
        models.append(best[1])
    out = b""
    for y in d["target"]:
        equations = [(m & 0xffffffff) | ((y >> i ^ m >> w) & 1) << w for i, m in enumerate(models)]
        x = gf2.solve_gf2(equations, w)
        assert x is not None
        out += x.to_bytes(4, "little")
    text = out.rstrip(b"\0").decode("ascii")
    assert hashlib.sha256(text.encode()).hexdigest() == d["answer_sha256"], text
    return text
