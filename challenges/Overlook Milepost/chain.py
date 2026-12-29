#!/usr/bin/env python3
"""Open the sealed notebook one page at a time (standard library only).

python -I -X utf8 chain.py          run every solver in pages/ in order and print the last page
python -I -X utf8 chain.py show     run the solvers, then summarise the first unsolved page
"""
import base64, hashlib, hmac, importlib.util, io, json, os, struct, sys, time, contextlib, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = os.path.join(HERE, "work", "pages")
sys.path.insert(0, os.path.join(HERE, "pages"))


def stage0():
    """Run solve.py on the image and return (notebook, native token)."""
    ns = {"__name__": "stage0", "IMAGE": os.path.join(HERE, "Overlook_Milepost.png")}
    exec(compile(open(os.path.join(HERE, "solve.py"), encoding="utf-8").read(), "solve.py", "exec"), ns)
    return ns["nb"], ns["token"]


def open_page(nb, n, previous):
    page = nb["pages"][n - 1]
    body = base64.b64decode(page["body"])
    key = hashlib.sha256(previous.encode() + bytes.fromhex(nb["salt"])).digest()
    stream, c = b"", 0
    while len(stream) < len(body):
        stream += hmac.new(key, struct.pack(">HI", n, c), hashlib.sha256).digest()
        c += 1
    plain = zlib.decompress(bytes(a ^ b for a, b in zip(body, stream)))
    assert hashlib.sha256(plain).hexdigest() == page["sha256"], "wrong answer before page %d" % n
    return plain.decode()


def short(value, limit=900):
    s = value if isinstance(value, str) else json.dumps(value)
    return s if len(s) <= limit else s[:limit] + " ...[%d chars]" % len(s)


def show(text):
    try:
        page = json.loads(text)
    except ValueError:
        print(short(text, 4000))
        return
    for key, value in page.items():
        if key == "evidence":
            for item in value:
                print("EVIDENCE", item.get("name"))
                for k in item:
                    if k != "name":
                        print("   ", k, short(item[k]))
        else:
            print(key.upper(), ":", value)


def main():
    os.makedirs(PAGES, exist_ok=True)
    nb, answer = stage0()
    n = 1
    while True:
        text = open_page(nb, n, answer)
        with open(os.path.join(PAGES, "p%d.json" % n), "w", encoding="utf-8", newline="") as f:
            f.write(text)
        print("VERIFIED page", n, flush=True)
        script = os.path.join(HERE, "pages", "p%02d.py" % n)
        if n == len(nb["pages"]) or not os.path.exists(script):
            break
        cache = os.path.join(PAGES, "a%d.txt" % n)
        if os.path.exists(cache) and "fresh" not in sys.argv:
            answer = open(cache, encoding="utf-8", newline="").read()
        else:
            spec = importlib.util.spec_from_file_location("p%02d" % n, script)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            t = time.time()
            answer = mod.solve(json.loads(text))
            print("  solved note %d in %.1fs" % (n, time.time() - t), flush=True)
            with open(cache, "w", encoding="utf-8", newline="") as f:
                f.write(answer)
        n += 1
    if "show" in sys.argv or n == len(nb["pages"]):
        show(text)


if __name__ == "__main__":
    main()
