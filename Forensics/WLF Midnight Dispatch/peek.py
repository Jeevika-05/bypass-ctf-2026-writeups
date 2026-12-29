#!/usr/bin/env python3
"""usage: python -E -P peek.py NN  -> show the puzzles of work/recordNN.bin"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from show import records, shape

for k, r in enumerate(records(f"work/record{int(sys.argv[1]):02d}.bin")):
    print("\n###", k, r["record"])
    print("SPEC:", r["specification"])
    for o in r["observations"]:
        print("OBS", o["name"], {a: shape(b) for a, b in o.items() if a != "name"})
