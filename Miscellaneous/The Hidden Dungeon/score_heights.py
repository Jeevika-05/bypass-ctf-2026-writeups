import json, sys
rows = []
for fn in sys.argv[1:]:
    for l in open(fn):
        d = json.loads(l)
        bad = tot = 0
        for t, c, r, h in d["cells"]:
            tot += 1
            water = h < 63
            if (t == "R") != water:
                bad += 1
        rows.append((bad / tot, bad, tot, d["ox"], d["oz"], d["miss"]))
rows.sort()
for r in rows[:12]:
    print("wrong %.3f (%d/%d) origin %d %d biomemiss %d  spawner %d %d" % (r + (r[3] + 57, r[4] + 91)))
