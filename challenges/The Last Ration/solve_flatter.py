#!/usr/bin/env python3
"""Run fast flatter LLL on the weighted embedding basis and scan rows.
Usage: python3 solve_flatter.py [rhf] [delta]
"""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from solve_lattice import try_candidate
import flatn

SYS = os.path.join(HERE, "work", "system.json")
REC = os.path.join(HERE, "work", "quarantine_receipts.json")
OUT = os.path.join(HERE, "work", "flatter_basis.txt")
M, N, D = 78, 176, 255

def main():
    rhf = float(sys.argv[1]) if len(sys.argv) > 1 else None
    delta = float(sys.argv[2]) if len(sys.argv) > 2 else None
    sysd = json.load(open(SYS))
    data = json.load(open(REC))
    sysd["rows"] = [[int(x) for x in r] for r in sysd["rows"]]
    sysd["rhs2"] = [int(x) for x in sysd["rhs2"]]
    qs, cuts = sysd["qs"], sysd["cuts"]
    weights = [1 << (20 - c) for c in cuts]
    s = 1 << 12
    rows = [[0] * D for _ in range(D)]
    for i in range(M):
        rows[i][i] = weights[i] * qs[i]
    for j in range(N):
        row = M + j
        for i in range(M):
            rows[row][i] = (sysd["rows"][i][j] * weights[i]) % (weights[i] * qs[i])
        rows[row][M + j] = s
    for i in range(M):
        rows[D - 1][i] = (sysd["rhs2"][i] * weights[i]) % (weights[i] * qs[i])
    rows[D - 1][D - 1] = 1
    print(f"flatter rhf={rhf} delta={delta} ...", flush=True)
    t0 = time.time()
    red = flatn.reduce(rows, rhf=rhf, delta=delta)
    print(f"flatter done {time.time() - t0:.1f}s", flush=True)
    with open(OUT, "w") as f:
        for r in red:
            f.write(" ".join(map(str, r)) + "\n")
    for idx, v in enumerate(red):
        res = try_candidate(v, sysd, data, M, N, s, weights)
        if res:
            print("FOUND at row", idx, flush=True)
            out = {"y": res["y"], "x": res["x"], "ledger": res["ledger"].hex(),
                   "key": res["key"].hex(), "plaintext_hex": res["pt"].hex(),
                   "tag_ok": res["tag_ok"], "words": [w.hex() for w in res["words"]]}
            json.dump(out, open(os.path.join(HERE, "work", "solution.json"), "w"))
            print("tag_ok:", res["tag_ok"])
            print("key:", res["key"].hex())
            print("plaintext:", repr(res["pt"]))
            return
    # print norms of first rows
    print("not found; first row norms:", [sum(x*x for x in r) for r in red[:3]], flush=True)

if __name__ == "__main__":
    main()
