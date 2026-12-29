#!/usr/bin/env python3
"""Show the puzzles in a decrypted record. usage: python -I show.py work/record01.bin [--full]"""
import json, struct, sys


def records(path):
    d = open(path, "rb").read()
    assert d[:4] == b"LNP3"
    i = 4
    while i < len(d):
        n = struct.unpack("<I", d[i:i + 4])[0]
        yield json.loads(d[i + 4:i + 4 + n])
        i += 4 + n


def shape(x, depth=0):
    s = json.dumps(x)
    if len(s) <= 160:
        return s
    if isinstance(x, dict):
        return "{" + ", ".join(f"{k}: {shape(v, depth+1)}" for k, v in x.items()) + "}"
    if isinstance(x, list):
        return f"[{len(x)} x {shape(x[0], depth+1)}]"
    return s[:120] + f"...({len(s)} chars)"


if __name__ == "__main__":
    for k, r in enumerate(records(sys.argv[1])):
        print(f"\n### {k}: {r.get('record')}")
        for key, v in r.items():
            if key == "specification":
                print("SPEC:", v)
            elif key == "observations":
                for o in v:
                    print("OBS", o["name"], {a: shape(b) for a, b in o.items() if a != "name"})
            elif key != "record":
                print(key, shape(v))
