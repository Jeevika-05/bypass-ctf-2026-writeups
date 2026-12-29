#!/usr/bin/env python3
"""Driver for the Firefly Infected Trials notebook.

python chain.py N        show puzzle N (needs result N-1 saved)        [N = 1 is the plain first experiment]
python chain.py N run    run pages/pNN.py on puzzle N, prove the result by opening page N+1, save both
python chain.py archive  open the sealed archive with the token (last page)
"""
import base64, hashlib, hmac, importlib.util, json, os, sys, time, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "work", "pages")
DOC = json.load(open(os.path.join(HERE, "Firefly_Infected_Trials.json"), encoding="utf-8"))
SEALED = {p["number"]: p for p in DOC["sealed_experiments"]}


def canon(result):
    return json.dumps(result, separators=(",", ":"), ensure_ascii=True)


def open_page(n, result):
    page = SEALED[n]
    key = hashlib.sha256(canon(result).encode("ascii")).digest()
    nonce, ct = bytes.fromhex(page["nonce"]), bytes.fromhex(page["ciphertext"])
    stream, counter = b"", 0
    while len(stream) < len(ct):
        stream += hashlib.sha3_256(key + nonce + counter.to_bytes(4, "big")).digest()
        counter += 1
    plain = bytes(a ^ b for a, b in zip(ct, stream))
    if hashlib.sha256(plain).hexdigest() != page["digest"]:
        raise ValueError("wrong result for puzzle %d (digest mismatch)" % (n - 1))
    return plain.decode("utf-8")


def path(name):
    return os.path.join(WORK, name)


def puzzle(n):
    """Puzzle record n as a dict (n=1 is the plain first experiment)."""
    if n == 1:
        return DOC["first_experiment"]
    text = open_page(n, json.load(open(path("r%d.json" % (n - 1)))))
    open(path("p%d.json" % n), "w", encoding="utf-8").write(text)
    return json.loads(text) if text.lstrip()[:1] in "{[" else text


def saved(n):
    if n == 1:
        return DOC["first_experiment"]
    text = open(path("p%d.json" % n), encoding="utf-8").read()
    return json.loads(text) if text.lstrip()[:1] in "{[" else text


def short(value, limit=1500):
    s = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return s if len(s) <= limit else s[:limit] + " ...[%d chars]" % len(s)


def show(n):
    p = saved(n)
    if not isinstance(p, dict):
        print(p)
        return
    for k, v in p.items():
        if k == "data" and isinstance(v, dict):
            print("DATA:")
            for kk, vv in v.items():
                print("   ", kk, ":", short(vv, 700))
        else:
            print(k.upper(), ":", short(v, 2500))


def solver(n):
    spec = importlib.util.spec_from_file_location("p%02d" % n, os.path.join(HERE, "pages", "p%02d.py" % n))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


if __name__ == "__main__":
    os.makedirs(WORK, exist_ok=True)
    if sys.argv[1] == "archive":
        token = open(path("p34.json"), encoding="utf-8").read().strip()
        arch = DOC["sealed_archive"]
        d = arch["descriptor"]
        key = hashlib.sha256(token.encode("ascii")).digest()
        ct, nonce, stream, counter = base64.b64decode(arch["data"]), bytes.fromhex(d["nonce"]), b"", 0
        while len(stream) < len(ct):
            stream += hmac.new(key, nonce + counter.to_bytes(4, "big"), hashlib.sha256).digest()
            counter += 1
        plain = zlib.decompress(bytes(a ^ b for a, b in zip(ct, stream)))
        assert hashlib.sha256(plain).hexdigest() == d["sha256"], "archive digest mismatch"
        open(os.path.join(HERE, "work", d["filename"]), "wb").write(plain)
        print("archive restored:", len(plain), "bytes ->", d["filename"])
        sys.exit()
    n = int(sys.argv[1])
    if sys.argv[2:] == ["run"]:
        t = time.time()
        result = solver(n).solve(saved(n))
        print("result %d (%.1fs): %s" % (n, time.time() - t, short(result, 600)))
        nxt = open_page(n + 1, result)  # raises if wrong
        json.dump(result, open(path("r%d.json" % n), "w"))
        open(path("p%d.json" % (n + 1)), "w", encoding="utf-8").write(nxt)
        print("VERIFIED: puzzle %d opened\n" % (n + 1))
        show(n + 1)
    else:
        show(n)
