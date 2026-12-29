import os, struct, zlib
import numpy as np
from collections import Counter

PATH = r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\The_Ladder_Tax.png"
OUT = r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\frames"

with open(PATH, "rb") as f:
    raw = f.read()

pos = 8
cur_fctl = None
cur_idat = bytearray()
frame_idats = []
while pos + 8 <= len(raw):
    ln, ct = struct.unpack(">I4s", raw[pos:pos+8])
    cd = raw[pos+8:pos+8+ln]
    pos += 12 + ln
    if ct == b"fcTL":
        if cur_fctl is not None:
            frame_idats.append((cur_fctl, bytes(cur_idat)))
            cur_idat = bytearray()
        cur_fctl = struct.unpack(">IIIIIHHBB", cd)
    elif ct == b"IDAT":
        cur_idat.extend(cd)
    elif ct == b"fdAT":
        cur_idat.extend(cd[4:])
    elif ct == b"IEND":
        if cur_fctl is not None:
            frame_idats.append((cur_fctl, bytes(cur_idat)))
        break

# 1. Extract anchors from filter log
def get_filters(idx):
    fctl, idat = frame_idats[idx]
    w = fctl[1]
    dec = zlib.decompress(idat)
    return list(dec[::w*3+1])

g1_sorted_idx = sorted(range(1, 9), key=lambda i: frame_idats[i][0][5])
print("G1 sorted by delay:", [(i, frame_idats[i][0][5]) for i in g1_sorted_idx])

digits = get_filters(0)
for idx in g1_sorted_idx:
    digits.extend(get_filters(idx))
print(f"Total base-5 digits: {len(digits)} (960 + 8*176 = {960+8*176})")

def from_b5(ds):
    v = 0
    for d in ds:
        v = v * 5 + d
    return v

anchor_count = from_b5(digits[:4])
print(f"Anchor count: {anchor_count} (digits[:4]={digits[:4]})")
anchors = []
for k in range(anchor_count):
    chunk = digits[4 + 8*k : 4 + 8*(k+1)]
    val_enc = from_b5(chunk)
    val = val_enc & 63
    rc = val_enc >> 6
    y, x = divmod(rc, 43)
    anchors.append((y, x, val))
print(f"First 10 anchors: {anchors[:10]}")
print(f"Last 5 anchors: {anchors[-5:]}")
# Sanity check anchor ranges
bad = [a for a in anchors if not (0 <= a[0] < 43 and 0 <= a[1] < 43 and 0 <= a[2] < 64)]
print(f"Out-of-range anchors: {len(bad)}")
print(f"Unique (y,x) anchors: {len(set((y,x) for y,x,v in anchors))}")
print(f"Remaining digits after anchors: {len(digits) - (4 + 8*anchor_count)}")
tail = digits[4 + 8*anchor_count:]
print(f"Tail unique: {set(tail[:50])} len={len(tail)}")

# 2. Decode Group 2 frames
base = np.load(os.path.join(OUT, "frame_000.npy"))
b2 = base[128:128+264, 64:64+72]

def decode_bits(arr, pos_is_one=True):
    d = (arr.astype(np.int16) - b2.astype(np.int16))[:, :, 0]
    blk = d[::6, ::6] # (44, 12)
    bits = (blk > 0).astype(int) if pos_is_one else (blk < 0).astype(int)
    a = 0
    b = 0
    for i in range(6):
        a = (a << 1) | int(bits[0, i])
        b = (b << 1) | int(bits[0, 6 + i])
    rows = []
    for j in range(43):
        v = 0
        for i in range(12):
            v = (v << 1) | int(bits[1 + j, i])
        rows.append(v)
    return a, b, rows

# Test polarity on label 1..7 and 44
by_label = {}
for idx in range(9, 129):
    lbl = frame_idats[idx][0][5]
    arr = np.load(os.path.join(OUT, f"frame_{idx:03d}.npy"))
    by_label.setdefault(lbl, []).append((idx, arr))

for pol in (True, False):
    totals = []
    good_hdr = 0
    disagree_stats = Counter()
    for lbl in sorted(by_label):
        copies = []
        hdrs = []
        for idx, arr in by_label[lbl]:
            a, b, rows = decode_bits(arr, pol)
            hdrs.append((a, b))
            if 1 <= a < 43 and 0 <= b < 43:
                bins = [None] * 43
                for j in range(43):
                    bins[(a * j + b) % 43] = rows[j]
                copies.append(bins)
            else:
                copies.append(None)
        if all(c is not None for c in copies):
            good_hdr += 1
            n_dis = 0
            maj = []
            for v in range(43):
                vals = [copies[0][v], copies[1][v], copies[2][v]]
                cnt = Counter(vals).most_common()
                if cnt[0][1] >= 2:
                    maj.append(cnt[0][0])
                else:
                    n_dis += 1
                    maj.append(None)
            disagree_stats[n_dis] += 1
            if n_dis == 0:
                totals.append((lbl, sum(maj)))
    print(f"\nPolarity pos_is_one={pol}: good_hdr={good_hdr}/40, disagree_stats={sorted(disagree_stats.items())}")
    if totals:
        print(f"  0-disagree labels: {[t[0] for t in totals]}")
        print(f"  their totals: {Counter(t[1] for t in totals).most_common(10)}")
