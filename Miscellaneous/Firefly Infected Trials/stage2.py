#!/usr/bin/env python3
"""Stage 2 of Firefly Infected Trials (restored archive).

python stage2.py dispatch      decode the dispatch from parity observations (GF(2) solve), check CRC32
python stage2.py N             open record N (needs previous answers saved), print it
python stage2.py N run         run stage2pages/qNN.py on record N, save its answer, open N+1
"""
import hashlib, importlib.util, json, os, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
W2 = os.path.join(HERE, "work", "stage2")
D = json.load(open(os.path.join(HERE, "work", "Firefly Infected Trials.json"), encoding="utf-8"))
CFG = D["configuration"]


def solve_gf2(rows, bits, nvars=64):
    """rows: ints (mask), bits: parities. Returns the unique solution x with parity(row&x)=bit, or raises."""
    piv = {}
    for r, b in zip(rows, bits):
        r |= b << nvars
        for c, pr in piv.items():
            if r >> c & 1:
                r ^= pr
        low = r & ((1 << nvars) - 1)
        if not low:
            if r >> nvars:
                raise ValueError("inconsistent observations")
            continue
        c = low.bit_length() - 1
        for k in piv:
            if piv[k] >> c & 1:
                piv[k] ^= r
        piv[c] = r
    if len(piv) < nvars:
        raise ValueError("underdetermined: rank %d" % len(piv))
    return sum((piv[c] >> nvars & 1) << c for c in range(nvars))


def dispatch():
    masks = [int(h, 16) for h in D["mask_rows"]]
    out = b""
    for block in D["observations"]:
        rows = [masks[r] for r, _ in block]
        bits = [p for _, p in block]
        out += solve_gf2(rows, bits).to_bytes(8, "little")
    return out[:CFG["dispatch_bytes"]], out


def open_record(n, previous):
    ct = bytes.fromhex(D["archive"][n - 1])
    seed = CFG["domain"].encode("ascii") + n.to_bytes(4, "big") + previous.encode("utf-8")
    plain = zlib.decompress(bytes(a ^ b for a, b in zip(ct, hashlib.shake_256(seed).digest(len(ct)))))
    return plain



def answers_path(n): return os.path.join(W2, "a%d.json" % n)
def batch_path(n): return os.path.join(W2, "q%d.json" % n)


def previous_for(n):
    if n == 1:
        return open(os.path.join(W2, "dispatch.txt"), "rb").read().decode("utf-8")
    return "\n".join(json.load(open(answers_path(n - 1), encoding="utf-8")))


def load_batch(n):
    if not os.path.exists(batch_path(n)):
        open(batch_path(n), "wb").write(open_record(n, previous_for(n)))
    return json.load(open(batch_path(n), encoding="utf-8"))


def show(n):
    b = load_batch(n)
    print("BATCH", n, {k: v for k, v in b.items() if k != "cases"})
    for i, c in enumerate(b["cases"]):
        print("\n#%d %s" % (i + 1, c["record"]))
        print(c["specification"])
        for o in c["observations"]:
            print("  OBS", o["name"], {k: (json.dumps(v)[:500] if k != "name" else v) for k, v in o.items() if k != "name"})


def run(n):
    b = load_batch(n)
    spec = importlib.util.spec_from_file_location("q%02d" % n, os.path.join(HERE, "stage2pages", "q%02d.py" % n))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    answers = [str(mod.SOLVERS[i](c)) for i, c in enumerate(b["cases"])]
    for a in answers:
        print("ANSWER:", a[:300])
    # prove: next batch must decompress with this key (skipped after the last batch)
    if n < CFG["count"]:
        nxt = open_record(n + 1, "\n".join(answers))
        open(answers_path(n), "w", encoding="utf-8").write(json.dumps(answers))
        open(batch_path(n + 1), "wb").write(nxt)
        print("VERIFIED: batch %d opened\n" % (n + 1))
        show(n + 1)
    else:
        print("FINAL:", open_record(n + 1, "\n".join(answers)) if n + 1 <= len(D["archive"]) else "\n".join(answers))


if __name__ == "__main__":
    os.makedirs(W2, exist_ok=True)
    if sys.argv[1] == "dispatch":
        d, full = dispatch()
        print("full", full)
        print("dispatch", d, "crc ok:", zlib.crc32(d) == CFG["dispatch_crc"])
        open(os.path.join(W2, "dispatch.txt"), "wb").write(d)
        sys.exit()
    n = int(sys.argv[1])
    run(n) if sys.argv[2:] == ["run"] else show(n)
