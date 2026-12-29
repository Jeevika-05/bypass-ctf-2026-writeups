import os, struct, zlib, itertools, hashlib
import numpy as np
from PIL import Image

PATH = r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\The_Ladder_Tax.png"
OUT = r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\frames"
VIS = r"d:\Kali  shared\bypass-ctf\challenges\The Ladder Tax\work\vis"

with open(PATH, "rb") as f:
    raw = f.read()

pos = 8
delays = []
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
        delays.append(cur_fctl[5])
    elif ct == b"IDAT":
        cur_idat.extend(cd)
    elif ct == b"fdAT":
        cur_idat.extend(cd[4:])
    elif ct == b"IEND":
        if cur_fctl is not None:
            frame_idats.append((cur_fctl, bytes(cur_idat)))
        break

# 1. Inspect Group 1: find all sign vectors w in {+1,-1}^8 whose dot product with ALL 25344 blocks is in {-8, +8}
base = np.load(os.path.join(OUT, "frame_000.npy"))
b1 = base[300:300+176, 64:64+576]
g1_list = []
for i in range(1, 9):
    arr = np.load(os.path.join(OUT, f"frame_{i:03d}.npy"))
    d = (arr.astype(np.int16) - b1.astype(np.int16))[:, :, 0]
    g1_list.append((delays[i], i, d[::2, ::2]))
g1_list.sort()
stack = np.stack([x[2] for x in g1_list], axis=0) # (8, 88, 288)
flat = stack.reshape(8, -1) # (8, 25344)

# Deduplicate the 256 unique vectors
uvecs = np.unique(flat.T, axis=0) # (256, 8)
print(f"Unique 8-vectors in G1: {len(uvecs)}")

# Find all w in {+1,-1}^8 (with w[0]=+1) such that uvecs @ w is in {-8, +8}
good_w = []
for rest in itertools.product([1, -1], repeat=7):
    w = np.array([1] + list(rest), dtype=np.int16)
    dots = uvecs @ w
    if np.all(np.abs(dots) == 8):
        good_w.append(w)

print(f"Found {len(good_w)} valid sign vectors (up to negation):")
for idx, w in enumerate(good_w):
    bits = ((flat.T @ w) == 8).astype(np.uint8) # 1 where +8, 0 where -8
    ones = bits.mean()
    # Save image preview
    img = (bits.reshape(88, 288) * 255).astype(np.uint8)
    Image.fromarray(img).save(os.path.join(VIS, f"g1_plane_{idx}.png"))
    # Pack bytes both MSB and LSB, both polarities
    b_pos = np.packbits(bits).tobytes()
    b_neg = np.packbits(1 - bits).tobytes()
    print(f"  w{idx}: {w.tolist()}  ones={ones:.4f}  head+={b_pos[:16]!r}  head-={b_neg[:16]!r}")

# Check orthogonality of good_w
if len(good_w) == 8:
    W = np.array(good_w)
    print("W @ W.T =\n", W @ W.T)
    # Try all 256 sign flips on the 8 planes? No, check pairs of 4 planes!
    # We have 8 binary planes P[0..7], each shape (88, 288) = 25344 bits = 3168 bytes!
    planes = [((flat.T @ w) == 8).astype(np.uint8) for w in good_w]
    # Also note plane with text is w = [1,1,1,1,1,-1,-1,-1]
    for idx, w in enumerate(good_w):
        if list(w) == [1, 1, 1, 1, 1, -1, -1, -1]:
            print(f"  TEXT plane is w{idx}")
    # Check if any plane or XOR of 4 planes starts with ASCII tag (e.g. LDR0, LDR1)
    print("\nSearching all 4-subset XORs of planes (both polarities) for ASCII tag / LDR:")
    for comb in itertools.combinations(range(8), 4):
        x = planes[comb[0]] ^ planes[comb[1]] ^ planes[comb[2]] ^ planes[comb[3]]
        for inv in (0, 1):
            xb = np.packbits(x ^ inv).tobytes()
            if xb[:4].isascii() and all(32 <= c < 127 for c in xb[:4]):
                length = struct.unpack(">H", xb[4:6])[0]
                if 0 < length < 3168 - 38:
                    sha_ok = hashlib.sha256(xb[6:6+length]).digest() == xb[6+length:6+length+32]
                    print(f"  MATCH comb={comb} inv={inv}: tag={xb[:4]!r} len={length} sha_ok={sha_ok} head={xb[6:40]!r}")
            elif b"LDR" in xb[:16]:
                print(f"  LDR in comb={comb} inv={inv}: {xb[:32]!r}")
    # Also check ALL subsets of size 1..8 and row-by-row packing? Wait, 25344 bits = 3168 bytes.
    # Print first 8 bytes of each single plane and all 1-byte XORs just in case text is on a plane
    for idx, p in enumerate(planes):
        b0 = np.packbits(p).tobytes()[:12]
        b1 = np.packbits(1-p).tobytes()[:12]
        print(f"  P{idx} mean={p.mean():.4f} b+={b0.hex()} b-={b1.hex()}")
    # Search for "LDR" in any 4-subset XOR with bit-flip or column order
    print("\nChecking all 4-subsets with printable 4-byte tag + valid sha256 (any polarity/offset):")
    found_any = False
    for comb in itertools.combinations(range(8), 4):
        x = planes[comb[0]] ^ planes[comb[1]] ^ planes[comb[2]] ^ planes[comb[3]]
        for inv in (0, 1):
            xb = np.packbits(x ^ inv).tobytes()
            for tag in (b"LDR0", b"LDR1"):
                pos_t = xb.find(tag)
                if pos_t >= 0:
                    print(f"  Found {tag} at {pos_t} in comb={comb} inv={inv}: {xb[pos_t:pos_t+32]!r}")
                    found_any = True
    if not found_any:
        print("  (none found with simple row-major packbits)")

# 2. Check PNG scanline filter bytes for ALL frames!
print("\n=== PNG SCANLINE FILTER LOG ===")
for i, (fctl, idat) in enumerate(frame_idats):
    seq, w, h, x, y, dnum, dden, disp, blend = fctl
    dec = zlib.decompress(idat)
    stride = w * 3 + 1
    ftypes = dec[::stride]
    if i <= 10 or len(set(ftypes)) > 1:
        uniq = sorted(set(ftypes))
        if i <= 10 or uniq != [0] or True:
            if i <= 10:
                print(f"  F{i:03d} (d={dnum:3d}, {w}x{h}): filter_uniq={uniq} len={len(ftypes)} first_32={list(ftypes[:32])}")
                if i == 0:
                    # Check if filter bytes encode ASCII or bits!
                    from collections import Counter
                    print(f"    F000 filter counts: {sorted(Counter(ftypes).items())}")
                    # print indices where filter != whatever is most common
                    mc = Counter(ftypes).most_common(1)[0][0]
                    alt = [(k, int(v)) for k, v in enumerate(ftypes) if v != mc]
                    print(f"    F000 non-{mc} count: {len(alt)} sample={alt[:40]}")
    else:
        pass
# Check non-constant filter frames
non_const = []
for i, (fctl, idat) in enumerate(frame_idats):
    w = fctl[1]
    dec = zlib.decompress(idat)
    ftypes = bytes(dec[::w*3+1])
    if len(set(ftypes)) > 1:
        non_const.append((i, fctl[5], len(ftypes), ftypes))
print(f"Total frames with >1 filter type: {len(non_const)}")
for i, d, ln, ft in non_const[:20]:
    print(f"  F{i:03d} (d={d:3d}, h={ln}): {list(ft[:40])} ... uniq={sorted(set(ft))}")
# Save F000 filter types to file
f0_dec = zlib.decompress(frame_idats[0][1])
f0_ft = bytes(f0_dec[::960*3+1])
print("\nF000 filter types (all 960):")
print("  hex[:120]:", f0_ft[:120].hex())
# Check if F000 filter types are binary (only 2 values)!
u0 = sorted(set(f0_ft))
print("  unique values:", u0)
if len(u0) >= 2:
    # check runs or printable ascii in packed bits
    for a, b in itertools.permutations(u0, 2):
        bits = [1 if c == b else 0 for c in f0_ft if c in (a, b)]
        bb = np.packbits(bits).tobytes()
        if any(k in bb for k in (b"LDR", b"ANCH", b"LOG", b"S=", b"0:", b"BYPASS")):
            print(f"  HIT ({a}->{0},{b}->{1}): {bb[:120]!r}")
