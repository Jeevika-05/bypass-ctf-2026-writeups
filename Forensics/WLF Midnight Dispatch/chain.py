#!/usr/bin/env python3
"""Open the LDA3 record chain, solving each record's puzzles to key the next one.
usage: python -I chain.py work/inner.pcap"""
import hashlib, json, os, struct, sys, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inner import load
from show import records
from puzzles import SOLVERS


def open_record(parts, seq, previous):
    key = next(k for k in parts if k[0] == "LDA3" and k[1] == seq)
    blob = b"".join(next(iter(parts[key][i])) for i in range(key[2]))
    ks = hashlib.shake_256(b"SR" + struct.pack(">I", seq) + previous.encode()).digest(len(blob))
    return zlib.decompress(bytes(a ^ b for a, b in zip(blob, ks)))


if __name__ == "__main__":
    _, parts, _ = load(sys.argv[1])
    previous = open("work/dispatch.txt").read()
    for seq in range(1, 19):
        try:
            plain = open_record(parts, seq, previous)
        except zlib.error:
            sys.exit(f"record {seq}: key wrong")
        path = f"work/record{seq:02d}.bin"
        open(path, "wb").write(plain)
        print(f"record {seq}: {len(plain)} bytes")
        if plain[:4] != b"LNP3":
            print("terminal:", plain[:500]); break
        answers = []
        for r in records(path):
            f = SOLVERS.get(r["record"])
            if not f:
                sys.exit(f"  no solver yet for {r['record']!r}")
            a = f(r["observations"])
            want = [o["json"]["answer_sha256"] for o in r["observations"]
                    if isinstance(o.get("json"), dict) and "answer_sha256" in o["json"]]
            check = "" if not want else (" sha OK" if hashlib.sha256(a.encode()).hexdigest() == want[0] else " sha BAD")
            print(f"  {r['record']}: {a[:70]}...{check}")
            answers.append(a)
        previous = "\n".join(answers)
