#!/usr/bin/env python3
"""Stage 3: walk the 32-object recovery list in work/stage2.sqlite, repair every object with the rule
on its catalogue card, check each RBL7 frame by CRC32 and XOR the 32 shares.
python -E -P stage3.py   -> work/dispatch.txt"""
import bz2, hashlib, itertools, json, lzma, random, sqlite3, struct, sys, zlib
from collections import Counter
from pathlib import Path

here = Path(__file__).resolve().parent
con = sqlite3.connect((here / "work" / "stage2.sqlite").as_uri() + "?mode=ro&immutable=1", uri=True)
REPAIR = {}


def repair(label):
    def add(f):
        REPAIR[label] = f
        return f
    return add


# ---------- shared helpers ----------
def gmul(a, b):
    r = 0
    while b:
        if b & 1:
            r ^= a
        a <<= 1
        if a & 0x100:
            a ^= 0x11B
        b >>= 1
    return r


INV = [0] + [next(b for b in range(1, 256) if gmul(a, b) == 1) for a in range(1, 256)]


def by_slot(rows):
    out = {}
    for slot, part, body, crc, aux in rows:
        out.setdefault(slot, {})[part] = body
    return out


def concat(rows):
    """Valid fragments joined in slot order (one body per slot)."""
    s = by_slot(rows)
    assert all(len(v) == 1 for v in s.values())
    return b"".join(next(iter(s[k].values())) for k in sorted(s))


def interpolate(points, p=257):
    """Coefficients (constant first) of the degree<len(points) polynomial through points."""
    n = len(points)
    m = [[pow(x, j, p) for j in range(n)] + [y] for x, y in points]
    for c in range(n):
        piv = next(r for r in range(c, n) if m[r][c])
        m[c], m[piv] = m[piv], m[c]
        iv = pow(m[c][c], -1, p)
        m[c] = [v * iv % p for v in m[c]]
        for r in range(n):
            if r != c and m[r][c]:
                f = m[r][c]
                m[r] = [(u - f * v) % p for u, v in zip(m[r], m[c])]
    return [row[n] for row in m]


def lane_fit(samples):
    """physical[j] = logical[perm[j]] ^ mask[j], majority vote over (logical, physical) hex pairs."""
    pairs = [(bytes.fromhex(a), bytes.fromhex(b)) for a, b in samples]
    w = len(pairs[0][0])
    out = []
    for j in range(w):
        (i, m), n = Counter((i, ph[j] ^ lg[i]) for lg, ph in pairs for i in range(w)).most_common(1)[0]
        assert n > len(pairs) * 0.6, (j, n)
        out.append((i, m))
    assert sorted(i for i, _ in out) == list(range(w))
    return out


# ---------- one repair per catalogue card ----------
@repair("Double-erasure stripes")
def double_erasure(card, rows):
    out = b""
    for slot, parts in sorted(by_slot(rows).items()):
        d = [parts[i][0] if i in parts else None for i in range(card["width"])]
        miss = [i for i, v in enumerate(d) if v is None]
        p, q = parts[9][0], parts[10][0]
        for i, v in enumerate(d):
            if v is not None:
                p ^= v
                q ^= gmul(i + 1, v)
        if len(miss) == 1:
            d[miss[0]] = p
        elif miss:
            a, b = miss
            d[a] = gmul(q ^ gmul(b + 1, p), INV[(a + 1) ^ (b + 1)])
            d[b] = p ^ d[a]
        out += bytes(d)
    return out


@repair("Mixed compression journal")
def mixed_compression(card, rows):
    out = b""
    for slot, parts in sorted(by_slot(rows).items()):
        hit = None
        for body in parts.values():
            for codec in (zlib.decompress, bz2.decompress, lzma.decompress):
                try:
                    plain = codec(body[8:])
                except Exception:
                    continue
                if hashlib.sha256(plain).digest()[:8] == body[:8]:
                    hit = plain
        out += hit
    return out


@repair("Circular offset window")
def circular(card, rows):
    data = concat(rows)
    for n in range(5, 21):
        for cand in (data[n:], data[:-n]):
            for r in range(len(cand)):
                rot = cand[r:] + cand[:r]
                if zlib.crc32(rot) == card["expected_crc"]:
                    return rot
    raise ValueError("no rotation matches")


@repair("Torn-byte checks")
def torn_bytes(card, rows):
    out = bytearray(card["length"])
    for slot, parts in by_slot(rows).items():
        body = next(iter(parts.values()))
        g = body[0]
        gaps = list(body[1:1 + g])
        want = struct.unpack(">I", body[1 + g:5 + g])[0]
        data = bytearray(body[5 + g:])
        assert g <= 3
        for fill in itertools.product(range(256), repeat=g):
            for i, v in zip(gaps, fill):
                data[i] = v
            if zlib.crc32(data) == want:
                break
        else:
            raise ValueError("no fill")
        out[slot:slot + len(data)] = data
    return bytes(out)


@repair("Rolled word bus")
def rolled_bus(card, rows):
    rol = lambda v, r: ((v << r) | (v >> (32 - r))) & 0xFFFFFFFF
    for r in range(32):
        masks = {ph ^ rol(lg, r) for lg, ph in card["probes"]}
        if len(masks) == 1:
            mask = masks.pop()
            break
    words = concat(rows)
    return b"".join(rol(int.from_bytes(words[i:i + 4], "little") ^ mask, (32 - r) % 32).to_bytes(4, "big")
                    for i in range(0, len(words), 4))


@repair("Extension-field read controller")
def extension_field(card, rows):
    pr = [(bytes.fromhex(a), bytes.fromhex(b)) for a, b in card["probes"]]
    coeffs = []
    for k in range(4):  # logical[k] = A[k] . physical + c[k]
        m = [list(ph) + [1, lg[k]] for lg, ph in pr]
        r = 0
        for c in range(5):
            piv = next(i for i in range(r, len(m)) if m[i][c])
            m[r], m[piv] = m[piv], m[r]
            iv = INV[m[r][c]]
            m[r] = [gmul(v, iv) for v in m[r]]
            for i in range(len(m)):
                if i != r and m[i][c]:
                    f = m[i][c]
                    m[i] = [u ^ gmul(f, v) for u, v in zip(m[i], m[r])]
            r += 1
        assert not any(row[5] for row in m[5:])
        coeffs.append([m[i][5] for i in range(5)])
    words = concat(rows)
    out = bytearray()
    for i in range(0, len(words), 4):
        v = list(words[i:i + 4]) + [1]
        for row in coeffs:
            acc = 0
            for a, b in zip(row, v):
                acc ^= gmul(a, b)
            out.append(acc)
    return bytes(out)


@repair("Cyclic transform pages")
def bwt(card, rows):
    out = b""
    for slot, parts in sorted(by_slot(rows).items()):
        body = next(iter(parts.values()))
        sentinel, primary, last = body[0], body[1], body[2:]
        nxt = sorted(range(len(last)), key=lambda i: (last[i], i))
        p, text = nxt[primary], bytearray()
        for _ in range(len(last)):
            text.append(last[p])
            p = nxt[p]
        assert text[-1] == sentinel and text.count(sentinel) == 1, (slot, text)
        out += bytes(text[:-1])
    return out


@repair("Detached lanes")
def detached_lanes(card, rows):
    fit = lane_fit(card["samples"])
    lanes = [next(iter(v.values())) for _, v in sorted(by_slot(rows).items())]
    out = bytearray()
    for r in range(len(lanes[0])):
        row = [0] * 9
        for j, (i, m) in enumerate(fit):
            row[i] = lanes[j][r] ^ m
        out += bytes(row)
    return bytes(out)


@repair("Page generation manifest")
def generations(card, rows):
    out = b""
    for slot, parts in sorted(by_slot(rows).items()):
        out += next(b for b in parts.values() if hashlib.sha256(b).hexdigest() == card["leaf_sha256"][slot])
    return out


@repair("Escaped run table")
def run_table(card, rows):
    d, out, i = concat(rows), bytearray(), 0
    while i < len(d):
        if d[i] != 0xFF:
            out.append(d[i])
            i += 1
        elif d[i + 1] == 0:
            out.append(0xFF)
            i += 2
        else:
            out += bytes([d[i + 2]]) * d[i + 1]
            i += 3
    return bytes(out)


@repair("Anonymous overlapping fragments")
def overlapping_windows(card, rows):
    pool = [r[2] for r in rows]
    n, ov = card["length"], card["overlap"]

    def grow(text, used):
        if len(text) >= n:
            return text if len(text) == n and hashlib.sha256(text).hexdigest() == card["full_sha256"] else None
        for i, body in enumerate(pool):
            if i not in used and body[:ov] == text[-ov:]:
                hit = grow(text + body[ov:], used | {i})
                if hit:
                    return hit

    for i, body in enumerate(pool):
        if body.startswith(bytes.fromhex(card["first_prefix"])):
            hit = grow(body, {i})
            if hit:
                return hit
    raise ValueError("no path")


@repair("Corrected nibble wire")
def nibble_wire(card, rows):
    bit = lambda v, i: (v >> i) & 1
    fit = []
    for j in range(7):
        hits = [(i, x) for i in range(7) for x in (0, 1)
                if all(bit(ph, j) == bit(lg, i) ^ x for lg, ph in card["calibration"])]
        assert len(hits) == 1, (j, hits)
        fit.append(hits[0])
    nibbles = []
    for ph in concat(rows):
        word = [0] * 8  # positions 1..7
        for j, (i, x) in enumerate(fit):
            word[i + 1] = bit(ph, j) ^ x
        syn = 0
        for pos in range(1, 8):
            if word[pos]:
                syn ^= pos
        if syn:
            word[syn] ^= 1
        nibbles.append(word[3] << 3 | word[5] << 2 | word[6] << 1 | word[7])
    return bytes(a << 4 | b for a, b in zip(nibbles[::2], nibbles[1::2]))


@repair("Overlapped residual strips")
def residual_strips(card, rows):
    out = b""
    xor = lambda a, b: bytes(x ^ y for x, y in zip(a, b))
    for slot, parts in sorted(by_slot(rows).items()):
        c = parts[2]
        b = xor(parts[1], c)
        out += xor(parts[0], b) + b + c
    return out


@repair("Scrambled sector addresses")
def sector_addresses(card, rows):
    m = card["modulus"]
    scale, bias = max(itertools.product(range(1, m), range(m)),
                      key=lambda ab: sum((ab[0] * l + ab[1]) % m == p for l, p in card["probes"]))
    s = {(slot - bias) * pow(scale, -1, m) % m: next(iter(v.values())) for slot, v in by_slot(rows).items()}
    assert sorted(s) == list(range(len(s)))
    return b"".join(s[i] for i in range(len(s)))


@repair("Prime-field coded sectors")
def prime_sectors(card, rows):
    out = b""
    for slot, parts in sorted(by_slot(rows).items()):
        pts = [(x, int.from_bytes(b, "big")) for x, b in sorted(parts.items())]
        coef = interpolate(pts[:8])
        assert all(sum(c * pow(x, j, 257) for j, c in enumerate(coef)) % 257 == y for x, y in pts)
        out += bytes(coef)
    return out


@repair("Corrupted field-coded sectors")
def corrupted_sectors(card, rows):
    rnd, out = random.Random(1), b""
    for slot, parts in sorted(by_slot(rows).items()):
        pts = [(x, int.from_bytes(b, "big")) for x, b in sorted(parts.items())]
        while True:
            coef = interpolate(rnd.sample(pts, 8))
            good = sum(sum(c * pow(x, j, 257) for j, c in enumerate(coef)) % 257 == y for x, y in pts)
            if good == len(pts) - 5:
                break
        out += bytes(coef)
    return out


@repair("Escaped frames")
def escaped_frames(card, rows):
    out = bytearray(card["length"])
    seen = set()
    for chunk in concat(rows).split(b"\x7e"):
        frame, i = bytearray(), 0
        while i < len(chunk):
            if chunk[i] == 0x7D and i + 1 < len(chunk):
                frame.append(chunk[i + 1] ^ 0x20)
                i += 2
            else:
                frame.append(chunk[i])
                i += 1
        if len(frame) >= 7 and frame[2] == len(frame) - 7 and \
                zlib.crc32(frame[:-4]) == int.from_bytes(frame[-4:], "big"):
            off = int.from_bytes(frame[:2], "big")
            out[off:off + frame[2]] = frame[3:-4]
            seen.update(range(off, off + frame[2]))
    assert len(seen) == card["length"], len(seen)
    return bytes(out)


@repair("Linked page allocation")
def linked_pages(card, rows):
    nodes = {}
    for slot, part, body, crc, aux in rows:
        prev, nxt, n = struct.unpack(">IIH", body[:10])
        if len(body) == 10 + n:
            nodes.setdefault(slot, []).append((prev, nxt, body[10:]))

    def walk(cur, prev, text, seen):
        for p, nxt, payload in nodes.get(cur, []):
            if p != prev:
                continue
            t = text + payload
            if nxt == 0:
                if len(t) == card["length"]:
                    yield t
            elif nxt not in seen:
                yield from walk(nxt, cur, t, seen | {nxt})

    found = set(walk(card["start"], 0, b"", {card["start"]}))
    good = [t for t in found if frame_ok(t)]
    assert len(good) == 1, (len(found), len(good))
    return good[0]


@repair("Torn Merkle tree")
def merkle(card, rows):
    slots = [list(v.values()) for _, v in sorted(by_slot(rows).items())]
    sha = lambda b: hashlib.sha256(b).digest()
    for choice in itertools.product(*slots):
        level = [sha(b) for b in choice]
        while len(level) > 1:
            if len(level) % 2:
                level.append(level[-1])
            level = [sha(level[i] + level[i + 1]) for i in range(0, len(level), 2)]
        if level[0].hex() == card["root"]:
            return b"".join(choice)
    raise ValueError("no coherent volume")


@repair("Local-clock journal")
def local_clock(card, rows):
    p = card["p"]
    for utc_at, tick_at in ((1, 2), (2, 1)):
        clocks = {}
        for ch in {r[0] for r in rows}:
            pr = [r for r in card["probes"] if r[0] == ch]
            votes = Counter((a, (r[tick_at] - a * r[utc_at]) % p) for r in pr for a in range(2, 30))
            clocks[ch] = votes.most_common(1)[0]
        items = []
        for ch, tick, body, crc, aux in rows:
            (a, b), _ = clocks[ch]
            items.append(((tick - b) * pow(a, -1, p) % p, body))
        if all(10000 <= t < 20000 for t, _ in items):
            return b"".join(b for _, b in sorted(items))
    raise ValueError("no clock model")


@repair("Stuffed transition samples")
def stuffed_nrzi(card, rows):
    level, ones, bits = card["initial"], 0, ""
    for s in concat(rows):
        b = int(s == level)
        level = s
        if ones == 5:
            ones = 0
            if b == 0:
                continue
        bits += str(b)
        ones = ones + 1 if b else 0
    return bytes(int(bits[i:i + 8], 2) for i in range(0, len(bits) // 8 * 8, 8))


@repair("Gray-coded sector bus")
def gray_bus(card, rows):
    ungray = lambda g: g ^ (g >> 1) ^ (g >> 2) ^ (g >> 3)
    s = by_slot(rows)
    out = b""
    for i in range(len(s)):
        body = next(iter(s[i ^ (i >> 1)].values()))
        out += bytes(ungray(b >> 4) << 4 | ungray(b & 15) for b in body)
    return out


@repair("Physical bus cache")
def bus_cache(card, rows):
    fit = lane_fit(card["calibration"])
    words = concat(rows)
    out = bytearray()
    for k in range(0, len(words), 8):
        row = [0] * 8
        for j, (i, m) in enumerate(fit):
            row[i] = words[k + j] ^ m
        out += bytes(row)
    return bytes(out)


@repair("Back-reference log")
def back_reference(card, rows):
    d, out, i = concat(rows), bytearray(), 0
    while i < len(d):
        if d[i] == 0:
            out.append(d[i + 1])
            i += 2
        else:
            assert d[i] == 1
            for _ in range(d[i + 2]):
                out.append(out[-d[i + 1]])
            i += 3
    return bytes(out)


@repair("Checkpoint patch log")
def checkpoints(card, rows):
    state, saved = bytearray.fromhex(card["initial"]), {}
    for slot, parts in sorted(by_slot(rows).items()):
        cmd = json.loads(next(iter(parts.values())))
        if cmd[0] == "save":
            saved[cmd[1]] = bytes(state)
        elif cmd[0] == "restore":
            state = bytearray(saved[cmd[1]])
        else:
            assert cmd[0] == "xor", cmd
            for k, v in enumerate(bytes.fromhex(cmd[2])):
                state[cmd[1] + k] ^= v
    return bytes(state)


@repair("Overlapping torn replicas")
def torn_replicas(card, rows):
    out = {}
    for slot, parts in by_slot(rows).items():
        for body in parts.values():  # rows were already filtered by CRC32
            for k, v in enumerate(body):
                assert out.setdefault(slot + k, v) == v
    assert sorted(out) == list(range(card["length"]))
    return bytes(out[i] for i in range(card["length"]))


@repair("Periodic export bias")
def periodic_bias(card, rows):
    bias = []
    for k in range(13):
        votes = Counter((bytes.fromhex(b)[i] - bytes.fromhex(a)[i]) & 255
                        for a, b in card["probes"] for i in range(k, len(a) // 2, 13))
        bias.append(votes.most_common(1)[0][0])
    out = bytearray(card["length"])
    for slot, parts in by_slot(rows).items():
        body = next(iter(parts.values()))
        out[slot:slot + len(body)] = bytes((v - bias[i % 13]) & 255 for i, v in enumerate(body))
    return bytes(out)


@repair("Canonical entropy page")
def huffman(card, rows):
    code, prev, table = 0, 0, {}
    for length, sym in sorted((l, s) for s, l in card["lengths"]):
        code <<= length - prev
        table[format(code, f"0{length}b")] = sym
        code += 1
        prev = length
    bits = "".join(f"{b:08b}" for b in concat(rows))[:card["bits"]]
    out, cur = bytearray(), ""
    for b in bits:
        cur += b
        if cur in table:
            out.append(table[cur])
            cur = ""
    assert not cur
    return bytes(out)


@repair("Torn mirror deltas")
def mirror_deltas(card, rows):
    out = b""
    for slot, parts in sorted(by_slot(rows).items()):
        pages = [bytes(a ^ b for a, b in zip(parts[0], parts[k])) for k in (1, 2) if k in parts]
        out += next(p for p in pages if zlib.crc32(p) == card["page_crc"][slot])
    return out


@repair("Adaptive dictionary volume")
def move_to_front(card, rows):
    table = {index: sym for sym, index in card["reset_probes"]}
    assert len(table) == 256
    d = [table[i] for i in range(256)]
    out = bytearray()
    for i in concat(rows):
        s = d.pop(i)
        d.insert(0, s)
        out.append(s)
    return bytes(out)


@repair("Cross-check pages")
def cross_check(card, rows):
    out = b""
    for slot, parts in sorted(by_slot(rows).items()):
        for row_part in (64, 65):
            cells = [parts[i][0] if i in parts else None for i in range(64)]
            par = parts[row_part]
            for y in range(8):
                miss = [x for x in range(8) if cells[y * 8 + x] is None]
                assert len(miss) == 1
                v = par[y]
                for x in range(8):
                    if x != miss[0]:
                        v ^= cells[y * 8 + x]
                cells[y * 8 + miss[0]] = v
            col_par = parts[129 - row_part]
            cols = [0] * 8
            for i, v in enumerate(cells):
                cols[i % 8] ^= v
            if bytes(cols) == col_par:
                break
        else:
            raise ValueError("parity mismatch")
        out += bytes(cells)
    return out


@repair("Permuted parity tags")
def parity_tags(card, rows):
    found = {}
    for slot, part, body, crc, aux in rows:
        hits = []
        for logical in range(len(rows)):
            plain = bytes(v ^ ((logical * 17 + j * 3) & 255) for j, v in enumerate(body[::-1]))
            if zlib.crc32(plain) == aux:
                hits.append((logical, plain))
        assert len(hits) == 1, (slot, len(hits))
        found[hits[0][0]] = hits[0][1]
    assert sorted(found) == list(range(len(rows)))
    return b"".join(found[i] for i in range(len(rows)))


# ---------- walk the list ----------
def frame_ok(block):
    return block[:4] == b"RBL7" and zlib.crc32(block[:-4]) == int.from_bytes(block[-4:], "big")


def main():
    vol = json.loads(con.execute("select value from directory where key='volume'").fetchone()[0])
    cards = {o: (l, json.loads(c)) for o, l, c in con.execute("select oid, label, card from catalog")}
    oid, shares, failed = vol["entry"], [], []
    seq = 0
    while oid != "0" * 24:
        label, card = cards[oid]
        rows = [r for r in con.execute("select slot, part, body, crc, aux from fragments where oid=?", (oid,))
                if zlib.crc32(r[2]) == r[3]]
        block = REPAIR[label](card, rows)
        assert len(block) >= card.get("length", 192), (label, len(block))
        block = block[:card.get("length", 192)]
        assert frame_ok(block), (seq, label, block[:24])
        assert int.from_bytes(block[4:6], "big") == seq, (label, seq)
        n = block[18]
        shares.append(block[19:19 + n])
        print(f"{seq:2d} {oid[:8]} {label}: CRC ok, share {n} bytes", flush=True)
        oid = block[6:18].hex()
        seq += 1
    assert seq == vol["objects"], seq
    out = bytearray(len(shares[0]))
    for s in shares:
        assert len(s) == len(out)
        out = bytearray(a ^ b for a, b in zip(out, s))
    print("dispatch:", bytes(out))
    (here / "work" / "dispatch.txt").write_bytes(bytes(out))


if __name__ == "__main__":
    main()
