#!/usr/bin/env python3
"""Work through the sealed notebook one page at a time.

python chain.py N        open page N (needs answer N-1), save it and show the puzzle
python chain.py N run    run pages/pNN.py on page N, then prove the answer by opening page N+1
"""
import importlib.util, json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "work", "pages")


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


core = _load("vc_core", os.path.join(HERE, "solve.py"))
DOC = core.load(os.path.join(HERE, "The_Vaccine_Courier.dat"))


def previous_answer(n):
    path = os.path.join(WORK, "a%d.txt" % (n - 1))
    return open(path, encoding="utf-8", newline="").read()


def open_note(n, previous):
    nb = DOC["notebook"]
    page = nb["pages"][n - 1]
    plain = core.open_page(page["body"], previous, bytes.fromhex(nb["salt"]), n)
    assert core.hashlib.sha256(plain).hexdigest() == page["sha256"], "wrong key for page %d" % n
    return plain.decode("utf-8")


def page_dict(n):
    path = os.path.join(WORK, "p%d.json" % n)
    if not os.path.exists(path):
        text = open_note(n, previous_answer(n))
        open(path, "w", encoding="utf-8", newline="").write(text)
    text = open(path, encoding="utf-8", newline="").read()
    try:
        return json.loads(text)
    except ValueError:
        return text


def solver(n):
    return _load("p%02d" % n, os.path.join(HERE, "pages", "p%02d.py" % n))


def short(value, limit=1200):
    s = value if isinstance(value, str) else json.dumps(value)
    return s if len(s) <= limit else s[:limit] + " ...[%d chars]" % len(s)


def show(n):
    page = page_dict(n)
    if not isinstance(page, dict):
        print(short(page, 4000))
        return
    for key, value in page.items():
        if key == "evidence":
            for item in value:
                print("EVIDENCE", item.get("name"), "keys", [k for k in item if k != "name"])
                for k in item:
                    if k != "name":
                        print("   ", short(item[k]))
        else:
            print(key.upper(), ":", value)


if __name__ == "__main__":
    os.makedirs(WORK, exist_ok=True)
    if not os.path.exists(os.path.join(WORK, "a0.txt")):
        open(os.path.join(WORK, "a0.txt"), "w", newline="").write(core.native_token(DOC))
    n = int(sys.argv[1])
    if sys.argv[2:] == ["run"]:
        start = time.time()
        answer = solver(n).solve(page_dict(n))
        print("answer %d (%.1fs): %s" % (n, time.time() - start, short(answer, 600)))
        nxt = open_note(n + 1, answer)  # raises if the answer is wrong
        open(os.path.join(WORK, "a%d.txt" % n), "w", encoding="utf-8", newline="").write(answer)
        open(os.path.join(WORK, "p%d.json" % (n + 1)), "w", encoding="utf-8", newline="").write(nxt)
        print("VERIFIED: page %d opened\n" % (n + 1))
        show(n + 1)
    else:
        show(n)
