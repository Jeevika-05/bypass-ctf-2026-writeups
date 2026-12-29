#!/usr/bin/env python3
"""Weighted CVP lattice attack on the joint system.
Usage (WSL): python3 solve_lattice.py [system.json] [receipts.json]
Builds 255-dim Kannan embedding (m=78 eqs weighted, n=176 bytes*4096),
reduces with LLL/BKZ, extracts bytes, verifies, decrypts flag.
"""
import json, hashlib, hmac, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from setup_system import build_system

def row_list(B, i, D):
    return [int(B[i, j]) for j in range(D)]

def try_candidate(v, sysd, data, m, n, s, weights):
    D = len(v)
    k = v[-1]
    if k not in (1, -1):
        return None
    sg = -k
    y = [0] * n
    # first m: d_i * e_i, last n: s * y
    # e_i not needed except sanity
    for i in range(m):
        num = sg * v[i]
        if num % weights[i] != 0:
            return None
        e = num // weights[i]
        c = sysd["cuts"][i]
        if not (-(1 << (c-1)) <= e < (1 << (c-1))):
            return None
    for j in range(n):
        num = sg * v[m + j]
        if num % s != 0:
            return None
        yy = num // s
        if not (-128 <= yy <= 127):
            return None
        y[j] = yy
    x = [v + 128 for v in y]
    # reconstruct words: byte vars 2w,2w+1 are word[0],word[1]
    words = [bytes([x[2*w], x[2*w+1]]) for w in range(88)]
    # verify receipts
    dispatchers = data["dispatchers"]
    tw = sysd["ticket_word"]
    for di, disp in enumerate(dispatchers):
        q = disp["field"]
        for rec in disp["receipts"]:
            cut, salt, coeffs, R = rec
            total = salt
            for j, a in enumerate(coeffs):
                wb = words[tw[di][j]]
                b0, b1 = wb[0], wb[1]
                if di == 0: bal = b0 + 256 * b1
                elif di == 1: bal = b1 + 256 * b0
                else: bal = b0 + 256 * (255 - b1)
                total = (total + a * bal) % q
            if (total >> cut) != R:
                return None
    # derive key and decrypt
    ledger = b"".join(words[w] for w in range(64))
    key = hashlib.sha256(b"SALT-LAKE/QUARANTINE\x00" + ledger).digest()
    tr = data["transmission"]
    nonce = bytes.fromhex(tr["nonce"])
    enc = bytes.fromhex(tr["dispatch"])
    stream = hashlib.shake_256(b"dispatch\x00" + key + nonce).digest(len(enc))
    pt = bytes(a ^ b for a, b in zip(enc, stream))
    tag = hmac.digest(key, b"receipt\x00" + enc + nonce, "sha256")
    return {"y": y, "words": words, "ledger": ledger, "key": key, "pt": pt,
            "tag_ok": tag.hex() == tr["seal"], "x": x}

def main():
    syspath = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "work", "system.json")
    recpath = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "work", "quarantine_receipts.json")
    sysd = json.load(open(syspath))
    data = json.load(open(recpath))
    # rows/rhs stored as strings
    sysd["rows"] = [[int(x) for x in r] for r in sysd["rows"]]
    sysd["rhs2"] = [int(x) for x in sysd["rhs2"]]
    m, n = sysd["m"], sysd["n"]
    qs, cuts = sysd["qs"], sysd["cuts"]
    weights = [1 << (20 - c) for c in cuts]
    s = 1 << 12
    D = m + n + 1
    print(f"m={m} n={n} D={D}", flush=True)

    from fpylll import IntegerMatrix, LLL, BKZ
    B = IntegerMatrix(D, D)
    # first m rows: weighted modulus diagonals
    for i in range(m):
        B[i, i] = weights[i] * qs[i]
    # variable rows
    for j in range(n):
        row = m + j
        for i in range(m):
            B[row, i] = (sysd["rows"][i][j] * weights[i]) % (weights[i] * qs[i])
        B[row, m + j] = s
    # Kannan embedding target row
    for i in range(m):
        B[D-1, i] = (sysd["rhs2"][i] * weights[i]) % (weights[i] * qs[i])
    B[D-1, D-1] = 1

    t0 = time.time()
    print("LLL...", flush=True)
    LLL.reduction(B, LLL.DEFAULT)
    print(f"LLL done in {time.time()-t0:.1f}s", flush=True)

    def scan(tag):
        for idx in range(min(10, D)):
            v = row_list(B, idx, D)
            res = try_candidate(v, sysd, data, m, n, s, weights)
            if res:
                print(f"FOUND at row {idx} after {tag}", flush=True)
                return res
        return None

    res = scan("LLL")
    if not res:
        for bs in (20, 30, 40):
            t1 = time.time()
            print(f"BKZ-{bs}...", flush=True)
            BKZ.reduction(B, BKZ.Param(block_size=bs, max_loops=4))
            print(f"BKZ-{bs} done in {time.time()-t1:.1f}s", flush=True)
            res = scan(f"BKZ-{bs}")
            if res:
                break
    if not res:
        # scan more rows
        for idx in range(D):
            v = row_list(B, idx, D)
            res = try_candidate(v, sysd, data, m, n, s, weights)
            if res:
                print("FOUND at row", idx, "full scan")
                break
    if not res:
        print("NOT FOUND", flush=True)
        sys.exit(1)
    print("tag_ok:", res["tag_ok"])
    print("key:", res["key"].hex())
    print("plaintext:", repr(res["pt"]))
    print("ledger:", res["ledger"].hex())
    # save words y for analysis
    out = {"y": res["y"], "x": res["x"], "ledger": res["ledger"].hex(),
           "key": res["key"].hex(), "plaintext_hex": res["pt"].hex(),
           "tag_ok": res["tag_ok"], "words": [w.hex() for w in res["words"]]}
    json.dump(out, open(os.path.join(HERE, "work", "solution.json"), "w"))

if __name__ == "__main__":
    main()
