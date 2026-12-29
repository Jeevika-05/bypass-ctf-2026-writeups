#!/usr/bin/env python3
"""Compact view of decrypted record N: python -E -P show.py N"""
import html, json, re, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
here = Path(__file__).resolve().parent
ART = re.compile(r"<article>\s*<h2>(.*?)</h2>\s*<pre>(.*?)</pre>\s*<script[^>]*>(.*?)</script>", re.S)


def articles(n):
    text = (here / "work" / "rec" / f"r{n}.html").read_text(encoding="utf-8")
    return [(html.unescape(t), html.unescape(s), json.loads(o)) for t, s, o in ART.findall(text)]


def brief(v, d=0):
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k}:{brief(x, d + 1)}" for k, x in v.items()) + "}"
    if isinstance(v, list):
        if len(v) > 4:
            return f"[{len(v)}x {brief(v[0], d + 1)}, {brief(v[1], d + 1)}, ...]"
        return "[" + ", ".join(brief(x, d + 1) for x in v) + "]"
    s = json.dumps(v)
    return s if len(s) <= 70 else s[:60] + f"...({len(s)})"


if __name__ == "__main__":
    for i, (t, s, obs) in enumerate(articles(int(sys.argv[1]))):
        print(f"\n## [{i}] {t}\n{s}")
        for o in obs:
            print(" OBS", o["name"], brief({k: v for k, v in o.items() if k != "name"}))
