# Stage 6: chronology constraints and the BWT + MTF + RLE codec
import glob, hashlib, itertools, json, struct, zlib
from collections import Counter

# record 0: slot sums force the six groups into consecutive blocks of four
j = json.load(open("stage06/r0/chronology.json"))
groups = sorted(j["groups"], key=lambda g: g["slot_sum"])
choices = []
for n, g in enumerate(groups):
    assert g["slot_sum"] == 16 * n + 6
    rank = {e: i + 1 for i, e in enumerate(sorted(g["members"]))}
    choices.append([p for p in itertools.permutations(g["members"])
                    if sum(rank[e] * (4 * n + k) for k, e in enumerate(p)) == g["weighted"]])


def order(n, seq):
    if n == 6:
        pos = {e: i for i, e in enumerate(seq)}
        if all(pos[a] < pos[b] for a, b in j["precedence"]) and zlib.crc32(",".join(seq).encode()) == j["order_crc32"]:
            yield ",".join(seq)
        return
    for p in choices[n]:
        yield from order(n + 1, seq + list(p))


(ans0,) = set(order(0, []))
print(ans0)

# record 1
card = json.load(open("stage06/r1/archive-card.json"))
cal = json.load(open("stage06/r1/codec-calibration.json"))
table = [None] * 95
for w in cal["witnesses"]:
    table[w["index"]] = Counter(w["observations"]).most_common(1)[0][0]
assert sorted(table) == list(range(32, 127))


def inverse_bwt(last):
    nxt = sorted(range(len(last)), key=lambda i: (last[i], i))
    for row in range(len(last)):
        out, p = bytearray(), nxt[row]
        for _ in last:
            out.append(last[p])
            p = nxt[p]
        yield bytes(out)


blocks = []
for path in sorted(glob.glob("stage06/r1/*.dat")):
    raw = open(path, "rb").read()
    crc, size, parent = struct.unpack_from(">IHB", raw)
    mtf, last = list(table), bytearray()
    for i in range(7, len(raw) - 1, 2):
        count, index = raw[i], raw[i + 1]
        if count == 0 or index >= 95:
            break
        for _ in range(count):
            c = mtf.pop(index if _ == 0 else 0) if False else mtf.pop(index)
            mtf.insert(0, c)
            last.append(c)
    if len(last) != size:
        continue
    for plain in inverse_bwt(bytes(last)):
        if zlib.crc32(plain) == crc:
            blocks.append((parent, crc, plain))
            break
print("valid blocks:", len(blocks))


def walk(pos, tag, msg, whole, crc):
    if pos == card["parts"]:
        for text in (msg, whole):
            if crc == card["terminal_crc32"] and hashlib.sha256(text).hexdigest() == card["archive_sha256"]:
                yield msg.decode()
                return
        return
    for parent, c, plain in blocks:
        if (pos == 0 or parent == tag) and int(plain[:2]) == pos:
            yield from walk(pos + 1, c & 255, msg + plain[3:], whole + plain, c)


ans1 = next(walk(0, 0, b"", b"", 0))
print(ans1)
open("prev_s7.txt", "w", newline="").write(ans0 + "\n" + ans1)
