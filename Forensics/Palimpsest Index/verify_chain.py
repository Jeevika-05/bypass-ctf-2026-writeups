#!/usr/bin/env python3
"""Open every record 1..61 in order from the dispatch and cached answers; any wrong key fails zlib."""
import os
import stage

HERE = os.path.dirname(os.path.abspath(__file__))
previous = "DISPATCH-DA1A39E06F54B507FA8DF85514F6775DDE6CC6230B467659"
for seq in range(1, 62):
    raw = stage.open_record(seq, previous)
    if seq == 61:
        print("records 1-60 open; record 61 =", raw)
        break
    stage.parse(raw)
    previous = open(os.path.join(HERE, "work", "answers", "%02d.txt" % seq), encoding="utf-8", newline="").read()
