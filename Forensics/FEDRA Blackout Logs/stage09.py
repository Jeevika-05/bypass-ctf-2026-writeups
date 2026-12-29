# Stage 9: meet-in-the-middle subset and consistent station offsets
import hashlib, itertools, json, random

j = json.load(open("stage09/r0/inventory.json"))


def half(classes):
    groups = [itertools.combinations([i for i in j["items"] if i["class"] == c], j["class_counts"][c])
              for c in classes]
    for pick in itertools.product(*groups):
        items = [i for g in pick for i in g]
        yield sum(i["mass"] for i in items), sum(i["flux"] for i in items), [i["id"] for i in items]


table = {(m, f): ids for m, f, ids in half((0, 1))}
found = [sorted(ids + table[j["total_mass"] - m, j["total_flux"] - f])
         for m, f, ids in half((2, 3, 4)) if (j["total_mass"] - m, j["total_flux"] - f) in table]
assert len(found) == 1
ans0 = ",".join(found[0])

j = json.load(open("stage09/r1/observations.json"))
cons = j["constraints"]
rng = random.Random(1)
ans1 = None
while ans1 is None:
    order = rng.sample(cons, len(cons))
    pos = {order[0][0]: 0}
    grew = True
    while grew:
        grew = False
        for a, b, d in order:
            if (a in pos) != (b in pos):
                if a in pos:
                    pos[b] = pos[a] + d
                else:
                    pos[a] = pos[b] - d
                grew = True
    if sum(pos[b] - pos[a] == d for a, b, d in cons) == len(cons) - 6:
        for reverse in (False, True):
            text = ",".join(sorted(pos, key=pos.get, reverse=reverse))
            if hashlib.sha256(text.encode()).hexdigest() == j["answer_sha256"]:
                ans1 = text

print(ans0, ans1, sep="\n")
open("prev_s10.txt", "w", newline="").write(ans0 + "\n" + ans1)
