"""Note 8: recover each axis map by offset voting, then match records on 4 of 5 channels."""
from collections import Counter


def solve(page):
    ev = {e["name"]: e["json"] for e in page["evidence"]}
    L = ev["left-register.json"]["records"]
    R = ev["right-register.json"]["records"]
    axes = []
    for i in range(5):
        votes = Counter()
        for j in range(5):
            for sg in (1, -1):
                for l in L:
                    for r in R:
                        votes[(j, sg, r["signature"][i] - sg*l["signature"][j])] += 1
        top = votes.most_common(2)
        assert top[0][1] > 2*top[1][1], top
        axes.append(top[0][0])
    assert sorted(a[0] for a in axes) == list(range(5))
    pairs = []
    for l in L:
        image = [sg*l["signature"][j] + off for j, sg, off in axes]
        m = [r["id"] for r in R if sum(a == b for a, b in zip(image, r["signature"])) >= 4]
        assert len(m) == 1, (l["id"], m)
        pairs.append((l["id"], m[0]))
    return ",".join("%s:%s" % p for p in sorted(pairs))
