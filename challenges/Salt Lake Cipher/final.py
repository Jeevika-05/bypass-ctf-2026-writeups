"""Stage 3: walk archive.entries. previous = dispatch, then each record's answers."""
import hashlib, json, zlib, contextlib, io

with contextlib.redirect_stdout(io.StringIO()):
    from stage2 import DISPATCH

d = json.load(open("work/restored_archive.json", encoding="utf-8"))
arc = d["archive"]


def open_entry(seq, previous):
    ct = bytes.fromhex(arc["entries"][seq - 1])
    ks = hashlib.shake_256(arc["control"]["domain"].encode("ascii") + seq.to_bytes(4, "big")
                           + previous).digest(len(ct))
    return zlib.decompress(bytes(a ^ b for a, b in zip(ct, ks)))



def show(folio):
    print("FOLIO", folio["folio"], [k for k in folio])
    for c in folio["cryptograms"]:
        print("\n==", c["record"])
        print(c["specification"])
        for o in c["observations"]:
            j = o.get("json", o.get("text"))
            print("  *", o["name"], len(json.dumps(j)), json.dumps(j)[:250])



def walk():
    """Open as many folios as the saved answers allow."""
    db = json.load(open("folios/answers.json", encoding="utf-8"))
    previous, seq, folio = DISPATCH, 1, None
    while seq <= len(arc["entries"]):
        try:
            pt = open_entry(seq, previous)
        except zlib.error:
            print("folio", seq, "does not open with the previous answers")
            break
        with open("work/folio%02d.json" % seq, "wb") as f:
            f.write(pt)
        try:
            folio = json.loads(pt)
        except ValueError:
            print("TERMINAL:", pt.decode())
            return
        names = [c["record"] for c in folio["cryptograms"]]
        if any(n not in db for n in names):
            break
        previous = "\n".join(db[n] for n in names).encode()
        seq += 1
    if folio:
        show(folio)


if __name__ == "__main__":
    walk()
