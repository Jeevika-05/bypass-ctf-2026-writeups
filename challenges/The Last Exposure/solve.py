#!/usr/bin/env python3
"""The Last Exposure: verify the hidden hash-chain records and print the genuine message.

The 20 records were read from the faint overlay text revealed by (replay frame - the exposure it repeats),
see records.py (render) and cap.py (CAP-IDs).  Rule from the intro card: NEXT = SHA256("PREV|NN|DATA")[0:8] (pipe-separated, found by brute force),
NN = two decimal digits (the SEQ number), UTF-8, no added spaces.  Start tag 9f07be62, end tag 61c61436, 5 blocks.
"""
import hashlib, itertools

START, END, BLOCKS = "9f07be62", "61c61436", 5
# (frame, seq, prev, next, data)
R = [
    (114, 3, "616aaf03", "f939324b", "n0_s1gn4l_"),
    (144, 3, "84437af6", "8238ab5a", "n3v3r_"),
    (149, 4, "ae1f3985", "3fe8e008", "h3r3"),
    (179, 2, "693a93d0", "90ac1074", "th3_w4rd_"),
    (193, 3, "90ac1074", "0669f8d2", "w4s_"),
    (212, 1, "9f07be62", "693a93d0", "BYPASS_CTF{"),
    (249, 4, "2009f83e", "92f3b4e7", "w3nt_d4rk"),
    (251, 5, "fbd226d1", "28aba32f", "}"),
    (375, 3, "84437af6", "04a46b25", "4lw4ys_"),
    (390, 5, "d52a77bc", "61c61436", "}"),
    (414, 4, "04a46b25", "b6cf587a", "w4tch1ng"),
    (444, 2, "693a93d0", "1cc6824c", "th3_r3l4y_"),
    (511, 4, "8238ab5a", "edf64ad1", "l0st_f0r3v3r"),
    (546, 2, "693a93d0", "84437af6", "th3_c4m3r4_"),
    (568, 3, "84437af6", "ae1f3985", "st1ll_"),
    (610, 3, "1cc6824c", "2009f83e", "n3v3r_"),
    (622, 2, "177cb821", "e60c0ef2", "br0k3n_"),
    (699, 4, "8238ab5a", "d52a77bc", "bl1nk3d"),
    (762, 4, "0669f8d2", "fbd226d1", "n3v3r_3mpty"),
    (858, 5, "92f3b4e7", "a769b943", "}"),
]

def tag(prev, seq, data):
    return hashlib.sha256(("%s|%02d|%s" % (prev, seq, data)).encode("utf-8")).hexdigest()[:8]

print("records whose NEXT equals SHA256(PREV||NN||DATA)[:8]:")
for fr, seq, prev, nxt, data in R:
    print("  frame %3d  seq %d  %s -> %s  %-14s %s" % (fr, seq, prev, nxt, data, "OK" if tag(prev, seq, data) == nxt else "FALSE"))

by_prev = {}
for r in R:
    if tag(r[2], r[1], r[4]) == r[3]:
        by_prev.setdefault((r[2], r[1]), []).append(r)
chains = []
def walk(prev, seq, acc):
    if seq > BLOCKS:
        if acc[-1][3] == END:
            chains.append(list(acc))
        return
    for r in by_prev.get((prev, seq), []):
        walk(r[3], seq + 1, acc + [r])
walk(START, 1, [])
print("\ngenuine chains from %s to %s: %d" % (START, END, len(chains)))
for c in chains:
    print("  frames", [r[0] for r in c], "tags", START, "->", " -> ".join(r[3] for r in c))
    print("FLAG:", "".join(r[4] for r in c))
