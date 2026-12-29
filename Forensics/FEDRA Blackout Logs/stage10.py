# Stage 10: qu/za mark subject/object, il/or mark number, ak/um/es mark tense
import hashlib, json

j = json.load(open("stage10/r0/parallel-corpus.json"))
TENSE = {"ak": "past", "um": "present", "es": "future"}
ORDER = {"past": "OVS", "present": "SOV", "future": "VSO"}
nouns, verbs = {}, {}
for e in j["examples"]:
    s, sn, v, o, on, tense = e["gloss"]
    words = dict(zip(ORDER[tense], e["utterance"].split()))
    for role, noun, number in (("S", s, sn), ("O", o, on)):
        if noun != "?":
            assert nouns.setdefault(words[role][2:], (noun, number)) == (noun, number)
    if v != "?":
        assert verbs.setdefault(words["V"][:-2], v) == v

out = []
for q in j["queries"]:
    q = q if isinstance(q, str) else q["utterance"]
    words = q.split()
    verb = [w for w in words if not w.startswith(("qu", "za"))]
    if len(verb) != 1:
        verb = [w for w in words if w[-2:] in TENSE]
    (verb,) = verb
    tense = TENSE[verb[-2:]]
    w = dict(zip(ORDER[tense], words))
    assert w["V"] == verb, q
    parts = []
    for role in "SVO":
        if role == "V":
            parts.append(verbs.get(verb[:-2], "?" + verb))
        else:
            parts += nouns.get(w[role][2:], ("?" + w[role], "?"))
    out.append("-".join(parts + [tense]))
ans0 = "|".join(out)
print(ans0)

j = json.load(open("stage10/r1/observations.json"))
cells = {}
for start, rot, frag in j["records"]:
    for k in range(16):
        v = frag[(k - rot) % 16]
        assert cells.setdefault((start + k) % 101, v) == v
ans1 = ",".join(str(cells[i]) for i in j["indices"])
assert hashlib.sha256(ans1.encode()).hexdigest() == j["answer_sha256"]
print(ans1)
if "?" not in ans0:
    open("prev_s11.txt", "w", newline="").write(ans0 + "\n" + ans1)
