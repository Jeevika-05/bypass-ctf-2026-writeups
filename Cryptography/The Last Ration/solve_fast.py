#!/usr/bin/env python3
"""Fast two-stage lattice solver.
Usage:
  python3 solve_fast.py lll
  python3 solve_fast.py bkz <block> <float_type> <precision>
Saved reduced basis in work/basis.txt (flat rows).
"""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from solve_lattice import try_candidate

SYS = os.path.join(HERE, "work", "system.json")
REC = os.path.join(HERE, "work", "quarantine_receipts.json")
BASIS = os.path.join(HERE, "work", "basis.txt")
WORKDIR = os.path.join(HERE, "work")
M, N, D = 78, 176, 255

def load_data():
    sysd = json.load(open(SYS))
    data = json.load(open(REC))
    sysd["rows"] = [[int(x) for x in r] for r in sysd["rows"]]
    sysd["rhs2"] = [int(x) for x in sysd["rhs2"]]
    return sysd, data

def build_matrix():
    sysd, _ = load_data()
    qs, cuts = sysd["qs"], sysd["cuts"]
    weights = [1 << (20 - c) for c in cuts]
    s = 1 << 12
    from fpylll import IntegerMatrix
    B = IntegerMatrix(D, D)
    for i in range(M):
        B[i, i] = weights[i] * qs[i]
    for j in range(N):
        row = M + j
        for i in range(M):
            B[row, i] = (sysd["rows"][i][j] * weights[i]) % (weights[i] * qs[i])
        B[row, M + j] = s
    for i in range(M):
        B[D-1, i] = (sysd["rhs2"][i] * weights[i]) % (weights[i] * qs[i])
    B[D-1, D-1] = 1
    return B, sysd, weights, s

def save_matrix(B):
    with open(BASIS, "w") as f:
        for i in range(B.nrows):
            f.write(" ".join(str(int(B[i, j])) for j in range(B.ncols)) + "\n")

def load_matrix():
    from fpylll import IntegerMatrix
    B = IntegerMatrix(D, D)
    with open(BASIS) as f:
        for i, line in enumerate(f):
            if not line.strip(): continue
            vals = line.split()
            for j, v in enumerate(vals):
                B[i, j] = int(v)
    return B

def scan(B, sysd, data, weights, s, maxrows=None):
    if maxrows is None: maxrows = D
    for idx in range(maxrows):
        v = [int(B[idx, j]) for j in range(D)]
        res = try_candidate(v, sysd, data, M, N, s, weights)
        if res:
            print("FOUND at row", idx, flush=True)
            out = {"y": res["y"], "x": res["x"], "ledger": res["ledger"].hex(),
                   "key": res["key"].hex(), "plaintext_hex": res["pt"].hex(),
                   "tag_ok": res["tag_ok"], "words": [w.hex() for w in res["words"]]}
            json.dump(out, open(os.path.join(WORKDIR, "solution.json"), "w"))
            print("tag_ok:", res["tag_ok"])
            print("key:", res["key"].hex())
            print("plaintext:", repr(res["pt"]))
            return res
    return None

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "lll"
    sysd, data = load_data()
    weights = [1 << (20 - c) for c in sysd["cuts"]]
    s = 1 << 12
    from fpylll import LLL, BKZ
    if mode == "lll":
        ft = sys.argv[2] if len(sys.argv) > 2 else "ld"
        meth = sys.argv[3] if len(sys.argv) > 3 else "fast"
        B, _, _, _ = build_matrix()
        t0 = time.time()
        print(f"LLL method={meth} float_type={ft}...", flush=True)
        LLL.reduction(B, method=meth, float_type=ft, delta=0.99)
        print(f"LLL done {time.time()-t0:.1f}s", flush=True)
        save_matrix(B)
        scan(B, sysd, data, weights, s)
    elif mode == "bkz":
        bs = int(sys.argv[2]) if len(sys.argv) > 2 else 20
        ft = sys.argv[3] if len(sys.argv) > 3 else "mpfr"
        prec = int(sys.argv[4]) if len(sys.argv) > 4 else 128
        B = load_matrix()
        t0 = time.time()
        print(f"BKZ-{bs} float_type={ft} prec={prec}...", flush=True)
        BKZ.reduction(B, BKZ.Param(block_size=bs, max_loops=2), float_type=ft, precision=prec)
        print(f"BKZ done {time.time()-t0:.1f}s", flush=True)
        save_matrix(B)
        scan(B, sysd, data, weights, s)

if __name__ == "__main__":
    main()
