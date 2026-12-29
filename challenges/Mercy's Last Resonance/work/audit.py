"""Stage 3: minimum weighted disagreement over one equation per bank, then open the next envelope. usage: audit.py OUTDIR"""
import sys, json, hashlib, hmac
out = sys.argv[1]
audit = json.load(open(out + "/audit.txt", encoding="utf-8"))
banks = json.load(open(out + "/coeffs.json"))
edges = json.load(open(out + "/edges.json"))
choices = [sorted(b["coeffs"]) for b in banks]

def proj(c, x, m):
    d = len(c) - 1
    return sum(ck * x ** k * 16 ** (d - k) for k, ck in enumerate(c)) % m

OPS = {"sum": lambda x, y: x + y, "difference": lambda x, y: x - y,
       "product": lambda x, y: x * y, "sum_twice": lambda x, y: x + 2 * y}
rows_at = {}
for r in audit["rows"]:
    assert 0 < r["right_bank"] - r["left_bank"] <= 2
    rows_at.setdefault(r["right_bank"], []).append(r)

def cost(r, i, j):
    m = r["modulus"]
    v = OPS[r["operation"]](proj(choices[r["left_bank"]][i], r["left_point"], m),
                            proj(choices[r["right_bank"]][j], r["right_point"], m)) % m
    return 0 if v == r["observed"] else r["weight"]

# DP over (choice of previous two banks); ties -> lexicographically smallest index sequence
states = {(i,): (0, (i,)) for i in range(8)}
for b in range(1, 24):
    new = {}
    for key, (c, seq) in states.items():
        for j in range(8):
            add = sum(cost(r, seq[r["left_bank"]], j) for r in rows_at.get(b, []))
            cand = (c + add, seq + (j,))
            k = cand[1][-2:]
            if k not in new or cand < new[k]: new[k] = cand
    states = new
best, seq = min(states.values())
ties = sum(1 for c, _ in states.values() if c == best)
print("minimum disagreement", best, "expected", audit["minimum_weighted_disagreement"], "tied end states", ties)
print("indices", seq)

material = []
for b in range(24):
    chosen = choices[b][seq[b]]
    e = next(e for e in edges[b] if chosen in (e[3], e[4]))
    partner = e[4] if chosen == e[3] else e[3]
    material.append([b, banks[b]["mode"], banks[b]["rho"], chosen, partner, e[5], e[6], e[7], e[8], e[9]])
env = audit["sealed_polarity_ledger"]
ct = bytes.fromhex(env["ciphertext_hex"])
key = hashlib.sha256(json.dumps(material, separators=(",", ":")).encode("ascii")).digest()
stream = b"".join(hmac.new(key, i.to_bytes(4, "big"), hashlib.sha256).digest() for i in range(len(ct) // 32 + 1))
pt = bytes(a ^ b for a, b in zip(ct, stream))
ok = hashlib.sha256(pt).hexdigest() == env["plaintext_sha256"]
print("sha256 match:", ok)
if ok:
    open(out + "/ledger.txt", "wb").write(pt)
    json.dump({"material": material, "indices": seq}, open(out + "/audit_solution.json", "w"))
    print(pt.decode("utf-8", "replace"))
