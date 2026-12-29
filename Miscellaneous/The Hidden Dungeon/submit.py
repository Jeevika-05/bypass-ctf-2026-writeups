#!/usr/bin/env python3
"""Submit a candidate dungeon (x, z) coordinate to The Hidden Dungeon API.
usage: submit.py <x> <z>
Reads the challenge id from work/challenge.json and cookies from
work/cookies.txt (curl-format cookie jar).
"""
import json
import subprocess
import sys

HERE = "/media/sf_Kali__shared/bypass-ctf/challenges/The Hidden Dungeon"
BASE = "http://20.207.193.56:8787"

with open(f"{HERE}/work/challenge.json") as f:
    challenge = json.load(f)

x = int(sys.argv[1])
z = int(sys.argv[2])
body = json.dumps({"id": challenge["id"], "x": x, "z": z})

cmd = [
    "curl", "-s", "-b", f"{HERE}/work/cookies.txt", "-c", f"{HERE}/work/cookies.txt",
    "-H", "Content-Type: application/json",
    "--data-binary", "@-",
    f"{BASE}/api/challenge/submit",
]
p = subprocess.run(cmd, input=body, capture_output=True, text=True)
print(p.stdout)
print(p.stderr, file=sys.stderr)
try:
    resp = json.loads(p.stdout)
    print("correct:", resp.get("correct"))
    if resp.get("correct"):
        print("FLAG:", resp["challenge"].get("flag"))
except Exception as e:
    print("parse error:", e)
