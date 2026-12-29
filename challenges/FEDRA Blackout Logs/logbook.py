# Last Logbook: correct the two clocks, match halves to headers, follow the parent chain
import hashlib, json
from collections import Counter

D = "stage01/r1/"
h = json.load(open(D + "headers.json"))
offset = {m: Counter(c["trusted"] - c["raw"] for c in h["clock_calibration"] if c["medium"] == m).most_common(1)[0][0]
          for m in ("amber", "obsidian")}
frags = {m: [(f["raw_time"] + offset[m], f["fragment"]) for f in json.load(open(D + m + ".json"))["fragments"]]
         for m in offset}
print("offsets:", offset)

valid = {}
for r in h["headers"]:
    near = {m: [p for t, p in frags[m] if abs(t - r["time"]) <= 2] for m in frags}
    for a in near["amber"]:
        for o in near["obsidian"]:
            line = f"{r['id']}|{r['sequence']}|{r['time']}|{a + o}|{r['parent']}"
            if hashlib.sha256(line.encode()).hexdigest() == r["digest"]:
                valid[r["digest"]] = (r, a + o)

chain, cur = [], h["terminal"]
while cur != h["genesis"]:
    r, payload = valid[cur]
    chain.append((r, payload))
    cur = r["parent"]
chain.reverse()
assert [r["sequence"] for r, _ in chain] == list(range(42))
ans = ",".join(r["id"] for r, _ in chain) + "|" + hashlib.sha256("".join(p for _, p in chain).encode()).hexdigest()
print(ans)
open("answer_logbook.txt", "w", newline="").write(ans)
