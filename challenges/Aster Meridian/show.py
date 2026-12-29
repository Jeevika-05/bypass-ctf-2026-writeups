#!/usr/bin/env python3
"""Show the latest (or given) record: each bulletin's text and data keys.  usage: python show.py [N]"""
import glob, json, sys
from run import bulletins
from records import HERE
f = str(HERE/"records"/f"{int(sys.argv[1]):03d}.html") if len(sys.argv) > 1 else sorted(glob.glob(str(HERE/"records"/"*.html")))[-1]
for title, text, files, art in bulletins(open(f, encoding="utf8").read()):
    print("##", title, "\n" + text)
    for n, v in list(files.items())[:5]:
        items = v.items() if isinstance(v, dict) else [("", v)]
        for k, w in items: print(" ", n, k, len(w) if hasattr(w, "__len__") else "", json.dumps(w)[:260])
    if not files: print(art[:1500])
