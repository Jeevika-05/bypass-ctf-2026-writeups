"""Note 3: two overlapping direct-sequence spread-spectrum frames."""
import base64, itertools, struct, zlib


def samples(e):
    raw = base64.b64decode(e["base64"])
    return struct.unpack("<%dh" % (len(raw) // 2), raw)


def bounds(chips, base, period):
    edges = [0]
    for c in range(1, chips + 1):
        edges.append(edges[-1] + base + (c % period == 0))
    return edges


def solve(page):
    ev = {e["name"]: e for e in page["evidence"]}
    rx = ev["receiver.json"]["json"]
    pilot, capture = samples(ev["pilot.i16"]), samples(ev["capture.i16"])
    timing = []
    for base, period in itertools.product(rx["base_candidates"], rx["extra_period_candidates"]):
        edges = bounds(len(pilot), base, period)
        ok, sign = True, 1 if pilot[0] > 0 else -1
        for c in range(len(pilot)):
            if edges[c] >= len(pilot):
                break
            if any((s > 0) != (sign > 0) for s in pilot[edges[c]:edges[c + 1]]):
                ok = False
                break
            sign = -sign
        if ok:
            timing.append((base, period))
    assert len(timing) == 1, timing
    base, period = timing[0]

    codes, sync = rx["chip_candidates"], [1 if b == "1" else -1 for b in rx["sync"]]
    nbits = len(sync) + rx["payload_bytes"] * 2 * 7
    edges = bounds(nbits * 31, base, period)
    prefix = [0] + list(itertools.accumulate(capture))

    def despread(start, code, bit):
        first = bit * 31
        return sum(code[i] * (prefix[start + edges[first + i + 1]] - prefix[start + edges[first + i]])
                   for i in range(31))

    lo, hi = rx["start_interval"]
    peaks = []
    for start in range(lo, min(hi + 1, len(capture) - edges[-1] + 1)):
        for n, code in enumerate(codes):
            corr = sum(s * despread(start, code, i) for i, s in enumerate(sync))
            peaks.append((abs(corr), start, n, 1 if corr > 0 else -1))
    peaks.sort(reverse=True)

    tried = []
    for strength, start, n, polarity in peaks:
        if any(n == m and abs(start - s) < 40 for s, m in tried):
            continue
        tried.append((start, n))
        bits = [int(polarity * despread(start, codes[n], i) > 0) for i in range(nbits)]
        coded = bits[len(sync):]
        words = rx["payload_bytes"] * 2
        nibbles = []
        for j in range(words):
            w = [coded[i * words + j] for i in range(7)]
            syndrome = 0
            for pos in range(1, 8):
                if w[pos - 1]:
                    syndrome ^= pos
            if syndrome:
                w[syndrome - 1] ^= 1
            nibbles.append(w[2] << 3 | w[4] << 2 | w[5] << 1 | w[6])
        data = bytes(nibbles[i] << 4 | nibbles[i + 1] for i in range(0, words, 2))
        if zlib.crc32(data[:-4]) == int.from_bytes(data[-4:], "big"):
            return data[:-4].decode("ascii")
        if len(tried) >= 8:
            break
    raise ValueError("no frame passed the CRC")
