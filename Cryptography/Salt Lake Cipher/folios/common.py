"""Helpers shared by the folio solvers."""
import hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def load(n):
    with open(os.path.join(ROOT, "work", "folio%02d.json" % n), encoding="utf-8") as f:
        folio = json.load(f)
    return {c["record"]: c for c in folio["cryptograms"]}


def obs(c, name):
    o = next(o for o in c["observations"] if o["name"] == name)
    return o.get("json", o.get("text"))


def save(record, answer):
    path = os.path.join(HERE, "answers.json")
    db = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    db[record] = answer
    with open(path, "w", encoding="utf-8") as f:
        json.dump(db, f, indent=1)


def check(c, answer):
    """True if answer (str) matches the record's sha256."""
    h = [o for o in c["observations"] if "json" in o and "answer_sha256" in o["json"]]
    want = h[0]["json"]["answer_sha256"] if h else None
    ok = want is None or hashlib.sha256(answer.encode()).hexdigest() == want
    print(c["record"], "->", answer, "| no hash" if want is None else "| sha ok" if ok else "| SHA MISMATCH")
    save(c["record"], answer)
    return ok
