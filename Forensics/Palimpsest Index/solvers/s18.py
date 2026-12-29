"""Solvers for record 18 puzzle types."""
import json
import zlib


def line_patterns(size, runs, total):
    """All bitmasks matching a clue; None is an erased (positive) run length."""
    free = total - sum(r for r in runs if r)
    out = []

    def place(i, pos, mask, spare, unknown):
        if i == len(runs):
            if not spare:
                out.append(mask)
            return
        if runs[i] is None:
            lengths = [spare] if unknown == 1 else range(1, spare - unknown + 2)
        else:
            lengths = [runs[i]]
        for n in lengths:
            if n < 1:
                continue
            rest = sum(r or 1 for r in runs[i + 1:]) + len(runs) - i - 2
            for start in range(pos, size - n - rest - (1 if i + 1 < len(runs) else 0) + 1):
                place(i + 1, start + n + 1, mask | ((1 << n) - 1) << start,
                      spare - (n if runs[i] is None else 0), unknown - (runs[i] is None))

    place(0, 0, 0, free, runs.count(None))
    return out


def ivory_mosaic(header, files):
    d = json.loads(files["damaged-clues.json"])
    n = d["size"]
    half = n // 2
    columns = d.get("columns") or d["cols"]
    lines = []  # (cell indices, candidates)
    for r, clue in enumerate(d["rows"]):
        lines.append(([r * n + c for c in range(n)], line_patterns(n, clue["runs"], clue["total"])))
    for c, clue in enumerate(columns):
        lines.append(([r * n + c for r in range(n)], line_patterns(n, clue["runs"], clue["total"])))
    counts = []  # (cell set as bitmask, exact number filled)
    quads = [(r0, c0) for r0 in (0, half) for c0 in (0, half)]
    for (r0, c0), want in zip(quads, d["quadrants"]):
        counts.append((sum(1 << (r * n + c) for r in range(r0, r0 + half) for c in range(c0, c0 + half)), want))
    counts.append((sum(1 << (i * n + i) for i in range(n)), d["diagonals"][0]))
    counts.append((sum(1 << (i * n + n - 1 - i) for i in range(n)), d["diagonals"][1]))
    solutions = []

    def propagate(cands, ones, zeros):
        while True:
            before = (ones, zeros)
            for k, (cells, _) in enumerate(lines):
                must = sum(1 << i for i, cell in enumerate(cells) if ones >> cell & 1)
                never = sum(1 << i for i, cell in enumerate(cells) if zeros >> cell & 1)
                keep = [p for p in cands[k] if p & must == must and not p & never]
                if not keep:
                    return None
                cands[k] = keep
                every, some = -1, 0
                for p in keep:
                    every &= p
                    some |= p
                for i, cell in enumerate(cells):
                    if every >> i & 1:
                        ones |= 1 << cell
                    elif not some >> i & 1:
                        zeros |= 1 << cell
            for mask, want in counts:
                have = bin(ones & mask).count("1")
                open_cells = mask & ~ones & ~zeros
                if have > want or have + bin(open_cells).count("1") < want:
                    return None
                if have == want:
                    zeros |= open_cells
                elif have + bin(open_cells).count("1") == want:
                    ones |= open_cells
            if ones & zeros:
                return None
            if (ones, zeros) == before:
                return ones, zeros

    def search(cands, ones, zeros):
        if len(solutions) > 1:
            return
        state = propagate(cands, ones, zeros)
        if state is None:
            return
        ones, zeros = state
        open_lines = [k for k in range(2 * n) if len(cands[k]) > 1]
        if not open_lines:
            solutions.append(ones)
            return
        k = min(open_lines, key=lambda j: len(cands[j]))
        cell = next(c for c in lines[k][0] if not (ones | zeros) >> c & 1)
        search(list(cands), ones | 1 << cell, zeros)
        search(list(cands), ones, zeros | 1 << cell)

    search([c for _, c in lines], 0, 0)
    assert len(solutions) == 1, len(solutions)
    return "".join(str(solutions[0] >> i & 1) for i in range(n * n))


def hamming(nibble):
    d = [nibble >> s & 1 for s in (3, 2, 1, 0)]
    return [d[0] ^ d[1] ^ d[3], d[0] ^ d[2] ^ d[3], d[0], d[1] ^ d[2] ^ d[3], d[1], d[2], d[3]]


def sheared_codebook(header, files):
    cal = json.loads(files["codebook-calibration.json"])
    cap = json.loads(files["capture.json"])
    perm, polarity = [], []
    for j in range(7):
        scores = sorted(((sum(hamming(v)[i] ^ pol == seen[j] for v, seen in cal["training"]), i, pol)
                         for i in range(7) for pol in (0, 1)), reverse=True)
        assert scores[0][0] > scores[1][0]
        perm.append(scores[0][1])
        polarity.append(scores[0][2])
    assert sorted(perm) == list(range(7))
    count = cap["word_count"]
    actual = {t["tag"]: t["actual_plane"] for t in cal["plane_tags"]}
    planes = {actual[tag]: cap["bits"][k * count:(k + 1) * count] for k, tag in enumerate(cap["planes"])}
    nibbles = []
    for w in range(count):
        word = [0] * 7
        for j in range(7):
            word[perm[j]] = int(planes[j][w]) ^ polarity[j]
        syndrome = 0
        for pos in range(1, 8):
            if word[pos - 1]:
                syndrome ^= pos
        if syndrome:
            word[syndrome - 1] ^= 1
        nibbles.append(word[2] << 3 | word[4] << 2 | word[5] << 1 | word[6])
    data = bytes(nibbles[i] << 4 | nibbles[i + 1] for i in range(0, count, 2))
    assert zlib.crc32(data[:-4]) == int.from_bytes(data[-4:], "big")
    return "%s|%s|%s" % (data[:-4].decode(), ",".join(map(str, perm)), "".join(map(str, polarity)))


SOLVERS = {"Ivory Mosaic: Missing Runs": ivory_mosaic, "Sheared Codebook": sheared_codebook}
