import os
#!/usr/bin/env python3
"""Build the joint linear system over 88 unknown 2-byte words (176 byte vars).
Reads work/quarantine_receipts.json + work/matching.json, writes work/system.json
and prints lattice statistics (target norm vs Gaussian heuristic).
"""
import json, math
BASE = os.path.dirname(os.path.abspath(__file__))

def build_system(data, matching, verbose=True):
    dispatchers = data["dispatchers"]
    sets = [d["tickets"] for d in dispatchers]
    order = matching["core_idx0_sorted_by_alias"]  # shared ids 0..63 in key order
    core0 = set(order)
    map0to1 = {int(k): int(v) for k, v in matching["map0to1"].items()}
    map0to2 = {int(k): int(v) for k, v in matching["map0to2"].items()}
    core1 = {v: i for i, (k, v) in enumerate(map0to1.items())}  # ticket1 -> shared id
    core2 = {v: i for i, (k, v) in enumerate(map0to2.items())}
    # assign shared id by order index
    shared_id0 = {ticket_idx: sid for sid, ticket_idx in enumerate(order)}
    # locals: ids 64..71 dispatcher0, 72..79 dispatcher1, 80..87 dispatcher2
    ticket_word = []
    next_local = 64
    for i in range(3):
        tw = []
        for j in range(len(sets[i])):
            if i == 0 and j in shared_id0:
                tw.append(shared_id0[j])
            elif i == 1 and j in core1:
                # core1 maps ticket1 -> sid (based on map0to1 dict iteration)
                tw.append(core1[j])
            elif i == 2 and j in core2:
                tw.append(core2[j])
            else:
                tw.append(next_local); next_local += 1
        ticket_word.append(tw)
    assert next_local == 88, next_local
    n = 2 * 88
    rows = []; rhs2s = []; qs = []; cuts = []
    # balance byte coefficients by field
    # i0: b0 + 256 b1 ; i1: 256 b0 + b1 ; i2: b0 - 256 b1 + 65280
    lin = [(1, 256, 0), (256, 1, 0), (1, -256, 65280)]
    for i, disp in enumerate(dispatchers):
        q = disp["field"]; c0, c1, cst = lin[i]
        tw = ticket_word[i]
        for rec in disp["receipts"]:
            cut, salt, coeffs, R = rec
            row = [0] * n
            const = 0
            for j, a in enumerate(coeffs):
                w = tw[j]
                row[2*w] = (row[2*w] + a * c0) % q
                row[2*w+1] = (row[2*w+1] + a * c1) % q
                const = (const + a * cst) % q
            B0 = (R * (1 << cut) - salt - const) % q
            S = sum(row) % q
            rhs = (B0 - 128 * S) % q
            rhs2 = (rhs + (1 << (cut - 1))) % q
            rows.append(row); rhs2s.append(rhs2); qs.append(q); cuts.append(cut)
    return {
        "n": n, "m": len(rows), "rows": rows, "rhs2": rhs2s, "qs": qs,
        "cuts": cuts, "ticket_word": ticket_word, "order": order,
    }

def stats(sysd):
    rows, qs, cuts = sysd["rows"], sysd["qs"], sysd["cuts"]
    m, n = sysd["m"], sysd["n"]
    # expected squared norm of (e, y), e centered uniform [-2^(c-1),2^(c-1))
    sum_e2 = sum((1 << (2*(c-1))) / 3.0 for c in cuts)  # variance of uniform [-A,A] is A^2/3
    sum_y2 = n * (256**2 / 12.0)
    target2 = sum_e2 + sum_y2
    # determinant = prod q_i
    log2det = sum(math.log2(q) for q in qs)
    d = m + n
    gh2 = (d / (2*math.pi*math.e)) * (2 ** (2*log2det/d))
    # root hermite gap: target / det^(1/d)
    gap = math.sqrt(target2) / (2 ** (log2det/d))
    print(f"m={m} n={n} d={d}")
    print(f"expected |e|^2={sum_e2:.3e} (2^{math.log2(sum_e2):.2f})  |y|^2={sum_y2:.3e}")
    print(f"target norm ~ 2^{0.5*math.log2(target2):.2f}")
    print(f"det^(1/d) = 2^{log2det/d:.2f}, GH = 2^{0.5*math.log2(gh2):.2f}")
    print(f"target/GH = {gap/math.sqrt(gh2):.3f}, gap(target/det^(1/d)) = 2^{math.log2(gap):.2f}")
    # per-field cuts and expected noise contribution
    idx = 0
    for f in range(3):
        cs = cuts[f*26:(f+1)*26]
        s2 = sum((1 << (2*(c-1))) / 3.0 for c in cs)
        print(f" field{f}: cuts={cs} sum_e2=2^{math.log2(s2):.2f}")

if __name__ == "__main__":
    import sys
    inp = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE, "quarantine_receipts.json")
    mpath = sys.argv[2] if len(sys.argv) > 2 else os.path.join(BASE, "matching.json")
    outp = sys.argv[3] if len(sys.argv) > 3 else os.path.join(BASE, "system.json")
    data = json.load(open(inp))
    matching = json.load(open(mpath))
    sysd = build_system(data, matching)
    stats(sysd)
    # convert rows to strings to be JSON safe (big ints)
    out = {
        "n": sysd["n"], "m": sysd["m"],
        "rows": [[str(x) for x in r] for r in sysd["rows"]],
        "rhs2": [str(x) for x in sysd["rhs2"]],
        "qs": sysd["qs"], "cuts": sysd["cuts"],
        "ticket_word": sysd["ticket_word"], "order": sysd["order"],
    }
    json.dump(out, open(outp, "w"))
    print("saved", outp)
