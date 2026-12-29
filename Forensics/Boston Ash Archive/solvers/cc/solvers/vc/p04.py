"""Note 4: canonical Huffman with four unknown lengths, lane interleaving and two bit bursts."""
import itertools, zlib


def solve(page):
    d = page["evidence"][0]["json"]
    lanes, size, want = d["lanes"], d["plaintext_length"], d["crc32"]
    sent = [int(b) for b in d["transmitted_bits"]]
    n = len(sent)
    # transmitted index of every original bit position
    order = [i for lane in range(lanes) for i in range(lane, n, lanes)]
    where = [0] * n
    for t, original in enumerate(order):
        where[original] = t
    missing = sorted(c for c, v in d["partial_lengths"].items() if v is None)
    windows = [[(s, l) for l in d["burst_lengths"] for s in range(a, b - l + 1)]
               for a, b in d["burst_windows"]]
    found = []
    for perm in set(itertools.permutations(d["erased_length_multiset"])):
        lengths = dict(d["partial_lengths"])
        lengths.update(zip(missing, perm))
        if sum(2.0 ** -v for v in lengths.values()) > 1:
            continue
        table, code, prev = {}, 0, 0
        for char, length in sorted(lengths.items(), key=lambda kv: (kv[1], kv[0])):
            code <<= length - prev
            table[(length, code)] = char
            code, prev = code + 1, length
        longest = max(lengths.values())
        for bursts in itertools.product(*windows):
            bits = sent[:]
            for start, length in bursts:
                for i in range(start, start + length):
                    bits[i] ^= 1
            out, value, width = [], 0, 0
            for pos in range(n):
                value = value << 1 | bits[where[pos]]
                width += 1
                char = table.get((width, value))
                if char:
                    out.append(char)
                    value = width = 0
                    if len(out) > size:
                        break
                elif width >= longest:
                    break
            else:
                if width == 0 and len(out) == size:
                    text = "".join(out)
                    if zlib.crc32(text.encode()) == want:
                        found.append((text, bursts, perm))
    assert len(found) == 1, found
    text, bursts, perm = found[0]
    return "%s|%s|%s" % (text, ",".join("%d:%d" % b for b in bursts),
                         ",".join("%s:%d" % cl for cl in zip(missing, perm)))
