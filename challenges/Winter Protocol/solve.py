#!/usr/bin/env python3
"""
Winter Protocol solver.

Same "chained-puzzle-archive" family as Cuttlefish/Nocturne Relay siblings
in this CTF: Winter_Protocol.txt line 0 is a JSON header describing:
  - a one-shot "dispatch" layer-graph puzzle (budgeted path maximizing
    reward through 57 layers of a 4-node graph, tie-broken lexicographically,
    read off one glyph per layer -> the initial "previous" string) that
    then decrypts record 1 of a 55-record XOR-SHAKE256+zlib chain (domain
    "WP"), exactly like Nocturne Relay's dispatch/NR chain but with
    record_encoding "cases array" instead of "NRC4".
  - each subsequent line N: "decimal sequence|base85 ciphertext", one
    record each; record N's key = SHAKE256(b"WP" + seq_u32be + previous)
    where previous = record (N-1)'s canonical answers joined by LF.
  - record 55 is terminal: decrypts straight to the flag (no JSON wrapper).

The user solved records 1-11 by hand (see winter_progress_r1-11.zip:
winter_stage1.py for the dispatch-layer solve + record 1 decrypt, chain.py's
opn() for the generic per-record decrypt, r1.py..r11.py for bespoke
per-puzzle-title solutions, a1.json..a11.json for the resulting answer
arrays). This picks up from record 12 using the SAME reusable-solver-
registry trick used for Nocturne Relay: wauto.py imports Aster Meridian's
solvers.py (@solver("title") registry) and Feral Circuit's run.py REG +
solvers/ (title->module, solve(data) signature) LIVE from their sibling
challenge folders in this same CTF root, and falls back to hand-written
local solvers (s_obliquedatum.py, s_sparsequad.py, s_lineofsight.py,
s_anisotropic.py, s_roadtime.py) for puzzle titles that don't exist in any
sibling yet.

Run `python3 wloop.py 12 55` to replay records 12-55 from scratch (uses the
cached r*.json/a*.json in work/ to skip already-decrypted/solved steps).
This file just decrypts the terminal record and prints the flag using the
final cached answers.
"""
import wauto

if __name__ == '__main__':
    previous = wauto.wchain.load_prev_answers(54)
    pt = wauto.wchain.decrypt(55, previous)
    print(pt.decode())
