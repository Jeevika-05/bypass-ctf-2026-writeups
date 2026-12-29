"""Fit candidate calibration maps (x->tag, y->export) over F65539, allowing bad rows."""
import itertools, json
from solve import nullspace

P = 65539
d = json.load(open("work/restored_archive.json", encoding="utf-8"))

MODELS = {
    "affine": lambda u, v: [u, 1, -v],
    "mobius": lambda u, v: [u, 1, -u * v, -v],
    "quadratic": lambda u, v: [u * u, u, 1, -v],
    "cubic": lambda u, v: [u ** 3, u * u, u, 1, -v],
    "inv_quad": lambda u, v: [v * v, v, 1, -u],
}

for si, s in enumerate(d["streams"]):
    cal = s["calibration"]
    for label, (i, j) in {"x->tag": (0, 1), "y->export": (2, 3)}.items():
        for name, f in MODELS.items():
            rows = [[c % P for c in f(r[i], r[j])] for r in cal]
            k = len(rows[0])
            best = (0, None)
            for sub in itertools.combinations(rows, k - 1):
                ns = nullspace(list(sub), k, P)
                if len(ns) == 1:
                    n = sum(sum(a * b for a, b in zip(r, ns[0])) % P == 0 for r in rows)
                    if n > best[0]:
                        best = (n, ns[0])
            print(si, label, name, best[0], "/", len(rows), best[1] if best[0] > k else "")
