"""Stage 2: rebuild the three 16x16 grids, pick the min-cost transversal, decrypt.
Run from this folder after solve3.py:  python solve4.py
"""
import collections, hashlib, hmac, json, struct, sys
from pathlib import Path
from ortools.sat.python import cp_model

blob = (Path(__file__).resolve().parent / "work" / "inner_row.bin").read_bytes()
assert blob[:4] == b"DRWR"
n = struct.unpack(">H", blob[4:6])[0]
meta = json.loads(blob[6:6 + n])
rec = blob[6 + n:6 + n + 256 * 9]

cells = []
for k in range(256):
    gid, mA, mB, mC, rel = struct.unpack(">HHHHB", rec[9 * k:9 * k + 9])
    g = (gid >> 8, (gid >> 4) & 15, gid & 15)
    cells.append((g, (mA, mB, mC), rel))

# triples allowed by the masks and the mod-13 relation
allowed = []
for g, m, rel in cells:
    allowed.append([(a, b, c)
                    for a in range(16) if m[0] >> a & 1
                    for b in range(16) if m[1] >> b & 1
                    for c in range(16) if m[2] >> c & 1
                    if (3*a + 5*b + 7*c + a*b + b*c + c*a) % 13 == rel])
print("candidate triples per cell:", sorted(collections.Counter(map(len, allowed)).items()))

model = cp_model.CpModel()
T = [{t: model.NewBoolVar(f"t{k}_{t}") for t in allowed[k]} for k in range(256)]
for k in range(256):
    model.AddExactlyOne(T[k].values())

units = [[16*r + c for c in range(16)] for r in range(16)]
units += [[16*r + c for r in range(16)] for c in range(16)]
for p in range(3):
    # rows, columns and that grid's own groups hold every symbol once
    groups = [[k for k in range(256) if cells[k][0][p] == q] for q in range(16)]
    for unit in units + groups:
        for s in range(16):
            model.AddExactlyOne(v for k in unit for t, v in T[k].items() if t[p] == s)
# pairwise orthogonality
for p, q in ((0, 1), (0, 2), (1, 2)):
    bucket = collections.defaultdict(list)
    for k in range(256):
        for t, v in T[k].items():
            bucket[t[p], t[q]].append(v)
    for s in range(16):
        for u in range(16):
            model.AddExactlyOne(bucket[s, u])

solver = cp_model.CpSolver()
solver.parameters.num_workers = 8
solver.parameters.max_time_in_seconds = 900
status = solver.Solve(model)
print("grid:", solver.StatusName(status), f"{solver.WallTime():.1f}s")
if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
    sys.exit(1)

sol = [next(t for t, v in T[k].items() if solver.Value(v)) for k in range(256)]
grids = [[[sol[16*r + c][p] for c in range(16)] for r in range(16)] for p in range(3)]
compact = lambda o: json.dumps(o, separators=(",", ":")).encode()
for name, cand in (("[A,B,C]", grids),
                   ("A|B|C bytes", bytes(grids[p][r][c] for p in range(3)
                                         for r in range(16) for c in range(16)))):
    data = cand if isinstance(cand, bytes) else compact(cand)
    print("grid sha256", name, hashlib.sha256(data).hexdigest() == meta["grid_sha256"])
Path("work/grids.json").write_bytes(compact(grids))

# minimum-cost transversal
m2 = cp_model.CpModel()
x = [m2.NewBoolVar(f"x{k}") for k in range(256)]
cost = []
for k in range(256):
    r, c = divmod(k, 16)
    (gA, gB, gC), (mA, mB, mC), _ = cells[k]
    A, B, C = sol[k]
    cost.append(((mA*131 + mB*137 + mC*149 + gA*73 + gB*193 + gC*211)
                 ^ (r*257 + c*19 + A*37 + B*41 + C*43)) % 65521)
keys = [[divmod(k, 16)[0] for k in range(256)], [k % 16 for k in range(256)]]
keys += [[cells[k][0][p] for k in range(256)] for p in range(3)]
keys += [[sol[k][p] for k in range(256)] for p in range(3)]
for key in keys:
    for s in range(16):
        m2.AddExactlyOne(x[k] for k in range(256) if key[k] == s)
m2.Minimize(sum(cost[k] * x[k] for k in range(256)))
s2 = cp_model.CpSolver()
s2.parameters.num_workers = 8
s2.parameters.max_time_in_seconds = 900
st = s2.Solve(m2)
pick = [k for k in range(256) if s2.Value(x[k])]
total = sum(cost[k] for k in pick)
print("transversal:", s2.StatusName(st), total, "expected", meta["minimum_cost"])

rows = []
for k in pick:  # already in ascending row order
    r, c = divmod(k, 16)
    rows.append([r, c, *sol[k], *cells[k][0]])
key = hashlib.sha256(compact(grids + [rows])).digest()
ct = bytes.fromhex(meta["sealed"]["ciphertext"])
stream = b"".join(hmac.new(key, struct.pack(">I", i), hashlib.sha256).digest()
                  for i in range(len(ct) // 32 + 1))
pt = bytes(a ^ b for a, b in zip(ct, stream))
ok = hashlib.sha256(pt).hexdigest() == meta["sealed"]["sha256"]
print("plaintext sha256 ok:", ok)
Path("work/stage3.json").write_bytes(pt)
print(pt.decode("utf-8", "replace"))
