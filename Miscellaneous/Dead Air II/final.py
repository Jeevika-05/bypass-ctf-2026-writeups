#!/usr/bin/env python3
"""Shut down / 'The last broadcast': the 15-beat cutoff sequence (East route)."""
from codes import RADIO, CONSOLE, MEMORY, ORDER, PAD

HOT = set("BDRUX")                                   # from Isolation
REPLAYED = {ORDER[i-1] for i in (2, 3, 7)}           # A, D, F
pos, hand, out = 0, 1, ""                            # East: first bead (socket 1), moving forward

for beat in range(15):
    caller = ORDER[beat % 8]
    if caller in REPLAYED:                           # replay flips the hand BEFORE the hop
        hand = -hand
    hop = int(RADIO[beat]) + 1
    pos = (pos + hand * hop) % 15
    bead, socket = MEMORY[pos], pos + 1
    line = "ABCDEFGHIJKLMNOPQRSTUVWXY"[(PAD[bead] + beat) % 25]
    sign = 1 if line in HOT else -1
    rack = (socket - 1 + sign * hop) % 36            # 0-based cell on the 36-letter rack
    out += CONSOLE[rack]
    print(f"beat {beat:2} {caller} hand={hand:+} hop={hop} bead={bead} socket={socket:2} "
          f"line={line} {'HOT ' if sign > 0 else 'COLD'} -> cell {rack+1:2} = {CONSOLE[rack]}")
print("TRANSMISSION:", out)
