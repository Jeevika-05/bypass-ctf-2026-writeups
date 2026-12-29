#!/usr/bin/env python3
"""Show the structure of record N's bulletin files.  usage: python peek.py N [chars]"""
import json, sys
from run import bulletins
from records import HERE
lim = int(sys.argv[2]) if len(sys.argv) > 2 else 300
for title, text, files, art in bulletins((HERE/"records"/f"{int(sys.argv[1]):03d}.html").read_text(encoding="utf8")):
    print("##", title)
    for n, v in list(files.items())[:6]:
        if isinstance(v, dict):
            for k, w in v.items(): print(" ", n, k, len(w) if hasattr(w, "__len__") else "", json.dumps(w)[:lim])
        else: print(" ", n, len(v), json.dumps(v)[:lim])
