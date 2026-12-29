#!/usr/bin/env python3
"""Solvers for the puzzles in the LDA3 record chain, keyed by record title.
Each takes the list of observation dicts and returns the canonical answer string."""
import hashlib, json
from collections import Counter

SOLVERS = {}


def puzzle(name):
    def reg(f):
        SOLVERS[name] = f
        return f
    return reg


def obs_json(obs, name=None):
    for o in obs:
        if "json" in o and (name is None or o["name"] == name):
            return o["json"]
    raise KeyError(name)


def poly_eval(c, x, p):
    r = 0
    for a in reversed(c):
        r = (r * x + a) % p
    return r


def solve_mod(rows, rhs, p):
    """Gaussian elimination mod prime p; free variables are set to 0. None if inconsistent."""
    m = [list(r) + [b] for r, b in zip(rows, rhs)]
    ncol, piv, r = len(rows[0]), [], 0
    for c in range(ncol):
        k = next((i for i in range(r, len(m)) if m[i][c] % p), None)
        if k is None:
            continue
        m[r], m[k] = m[k], m[r]
        inv = pow(m[r][c], -1, p)
        m[r] = [v * inv % p for v in m[r]]
        for i in range(len(m)):
            if i != r and m[i][c]:
                f = m[i][c]
                m[i] = [(a - f * b) % p for a, b in zip(m[i], m[r])]
        piv.append(c)
        r += 1
    if any(row[-1] % p for row in m[r:]):
        return None
    x = [0] * ncol
    for i, c in enumerate(piv):
        x[c] = m[i][-1]
    return x


def berlekamp_welch(points, k, p):
    """Recover the k coefficients (constant first) of a polynomial from points with errors."""
    n = len(points)
    for e in range((n - k) // 2, -1, -1):
        rows, rhs = [], []
        for x, y in points:  # Q(x) - y*(E(x)-x^e) = y*x^e
            rows.append([pow(x, j, p) for j in range(k + e)] + [-y * pow(x, j, p) % p for j in range(e)])
            rhs.append(y * pow(x, e, p) % p)
        sol = solve_mod(rows, rhs, p)
        if sol is None:
            continue
        q, err = sol[:k + e], sol[k + e:] + [1]
        quo, rem = [0] * k, q[:]
        for i in range(k - 1, -1, -1):
            quo[i] = rem[i + e]
            for j, v in enumerate(err):
                rem[i + j] = (rem[i + j] - quo[i] * v) % p
        if not any(rem) and sum(poly_eval(quo, x, p) != y for x, y in points) <= e:
            return quo
    return None


@puzzle("Drift Register")
def drift_register(obs):
    d = obs_json(obs)
    models = {}
    for dev in sorted({c["device"] for c in d["calibration"]}):
        cal = [c for c in d["calibration"] if c["device"] == dev]
        fits = []
        for g in d["gain_options"]:
            for per in range(d["step_period_bounds"][0], d["step_period_bounds"][1] + 1):
                b, n = Counter(c["raw"] - g * c["reference"] - c["reference"] // per for c in cal).most_common(1)[0]
                if d["bias_bounds"][0] <= b <= d["bias_bounds"][1]:
                    fits.append((n, g, b, per))
        fits.sort(reverse=True)
        assert fits[0][0] == len(cal) - d["bad_per_device"] and fits[1][0] < fits[0][0], fits[:3]
        models[dev] = fits[0][1:]
    events = []
    for ev in d["events"]:
        g, b, per = models[ev["device"]]
        lo, hi = -10**9, 10**9
        while lo < hi:
            mid = (lo + hi) // 2
            if g * mid + b + mid // per < ev["raw"]:
                lo = mid + 1
            else:
                hi = mid
        assert g * lo + b + lo // per == ev["raw"], ev
        events.append((lo, ev["id"]))
    assert len({t for t, _ in events}) == len(events)
    return (",".join(i for _, i in sorted(events)) + "|"
            + ";".join(f"{k}:{g},{b},{per}" for k, (g, b, per) in sorted(models.items())))


@puzzle("Numbered Shares")
def numbered_shares(obs):
    d = obs_json(obs)
    p = d["p"]
    where = {((x * x + 17 * x + 9) % p, (x**3 + 3 * x) % p): x for x in range(1, 101)}
    pts = [(where[(a, b)], c) for a, b, c in d["shares"]]
    return ",".join(map(str, berlekamp_welch(pts, 12, p)))


@puzzle("Trellis Echo")
def trellis_echo(obs):
    import zlib
    cap, known = obs_json(obs, "capture.json"), obs_json(obs, "known-experiments.json")
    ch = known["output_channels"]
    parity = [bin(i).count("1") & 1 for i in range(32)]
    xs, outs = [], []
    for t in known["training"]:
        h = 0
        for i, b in enumerate(t["input"]):
            x = (h << 1) | int(b)
            h = x & 15
            xs.append(x)
            outs.append(t["output"][ch * i:ch * i + ch])
    model = []
    for c in range(ch):
        score = lambda m: sum(parity[x & m[0]] ^ m[1] == int(o[c]) for x, o in zip(xs, outs))
        model.append(max(((m, pol) for m in range(1, 32) for pol in (0, 1)), key=score))
    enc = cap["encoded"]
    best = {0: (0, [])}
    for i in range(len(enc) // ch):
        sym = enc[ch * i:ch * i + ch]
        nxt = {}
        for s, (cost, bits) in best.items():
            for b in (0, 1):
                x = (s << 1) | b
                c = cost + sum((parity[x & m] ^ pol) != int(sym[j]) for j, (m, pol) in enumerate(model))
                if (x & 15) not in nxt or c < nxt[x & 15][0]:
                    nxt[x & 15] = (c, bits + [b])
        best = nxt
    bits = "".join(map(str, best[0][1][:-cap["tail_bits"]]))
    data = int(bits, 2).to_bytes(len(bits) // 8, "big")
    assert len(data) == cap["payload_bytes"] and zlib.crc32(data[:-4]) == int.from_bytes(data[-4:], "big"), data
    return (data[:-4].decode() + "|" + ",".join(str(m) for m, _ in model) + "|"
            + "".join(str(p) for _, p in model))


@puzzle("Differential Stream")
def differential_stream(obs):
    import base64, struct, zlib
    card = obs_json(obs, "card.json")
    frames = {}
    for o in obs:
        if "base64" not in o:
            continue
        raw = base64.b64decode(o["base64"])
        seq, parent, ln, crc = struct.unpack(">HIHI", raw[:12])
        body = raw[12:]
        if len(body) != ln:
            continue
        prev, out = 0, bytearray()
        for c in body:
            prev = c ^ prev ^ ((parent ^ seq * 41) & 255)
            out.append(prev)
        if zlib.crc32(out) == crc:
            frames[(seq, parent)] = (bytes(out), crc)
    data, seq, parent = b"", 0, 0
    while (seq, parent) in frames:
        chunk, parent = frames[(seq, parent)]
        data += chunk
        seq += 1
    assert len(data) == card["size"] and parent == card["terminal_crc"]
    assert hashlib.sha256(data).hexdigest() == card["archive_sha256"]
    return data[256:304].decode("ascii")


@puzzle("Latent Channel")
def latent_channel(obs):
    d = obs_json(obs)
    tr, em, o, n = d["transition_cost"], d["emission_cost"], d["observations"], len(d["states"])
    rest = [[0 if s == d["terminal"] else 10**12 for s in range(n)]]
    for sym in reversed(o):
        rest.append([min(tr[i][j] + em[j][sym] + rest[-1][j] for j in range(n)) for i in range(n)])
    rest.reverse()
    s, path = d["start"], ""
    for t, sym in enumerate(o):
        s = min(range(n), key=lambda j: (tr[s][j] + em[j][sym] + rest[t + 1][j], d["states"][j]))
        path += d["states"][s]
    return f"{rest[0][d['start']]}|{path}"


@puzzle("Redundant Delta Log")
def redundant_delta_log(obs):
    import itertools, zlib
    d = obs_json(obs)
    groups = {}
    for seq, key, prev, stored, crc in d["rows"]:
        delta = [c ^ key for c in stored]
        delta[0] ^= prev
        groups.setdefault((seq, crc), []).append(delta)
    out = {}
    for (seq, crc), reps in groups.items():
        cands = [[v for v, _ in Counter(col).most_common()] for col in zip(*reps)]
        for choice in itertools.product(*cands):
            prev, plain = 0, bytearray()
            for x in choice:
                prev ^= x
                plain.append(prev)
            if zlib.crc32(plain) == crc:
                out[seq] = bytes(plain)
                break
    seqs = sorted(out)
    assert len(seqs) == len({s for s, _ in groups}), "unrecovered rows"
    return b"".join(out[s] for s in seqs).decode("ascii")


@puzzle("Circular Multiplication")
def circular_multiplication(obs):
    d = obs_json(obs)
    p = d["p"]
    n = len(d["target"][0])
    conv = lambda a: [[a[(i - j) % n] for j in range(n)] for i in range(n)]
    rows, rhs = [], []
    for x, y in d["probes"]:
        rows += conv(x)
        rhs += y
    h = solve_mod(rows, rhs, p)
    assert h is not None, "probes inconsistent"
    out = []
    for t in d["target"]:
        out += solve_mod(conv(h), t, p)
    return bytes(out).rstrip(b"\0").decode("ascii")


def wav_stereo(obs, name):
    import base64, io, wave
    import numpy as np
    raw = next(o["base64"] for o in obs if o["name"] == name)
    w = wave.open(io.BytesIO(base64.b64decode(raw.strip('"'))))
    a = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels()).astype(float)
    return a, w.getframerate()


@puzzle("Phantom Choir: Detuned Pilot")
def phantom_choir(obs):
    import zlib
    import numpy as np
    card = obs_json(obs, "receiver-card.json")
    pilot, fs = wav_stereo(obs, "pilot.wav")
    a, _ = wav_stereo(obs, "receiver.wav")
    diff = a[:, 0] - a[:, 1]
    pd = pilot[:, 0] - pilot[:, 1]
    nz = np.flatnonzero(np.abs(pd) > 100)
    gap = np.flatnonzero(np.diff(nz) > 40)
    bursts = list(zip(np.r_[nz[0], nz[gap + 1]], np.r_[nz[gap], nz[-1]] + 1))
    assert len(bursts) == 2, bursts
    nominal = card["nominal_pilot_samples"]
    from fractions import Fraction
    ratio = Fraction(int(sum(e - s for s, e in bursts)), sum(nominal)).limit_denominator(40)
    print(f"    pilot bursts {[int(e - s) for s, e in bursts]} -> stretch {ratio}")
    lens = [round(x * ratio) for x in nominal]
    freqs = [f / float(ratio) for f in card["low_nominal_hz"] + card["high_nominal_hz"]]
    abc = card["alphabet"]
    basis = {L: np.exp(-2j * np.pi * np.outer(freqs, np.arange(L)) / fs) for L in lens}

    def decode(start, first, count):
        text, pos, score = "", start, 0.0
        for i in range(count):
            L = lens[(first + i) % 2]
            seg = diff[pos:pos + L]
            if len(seg) < L:
                return None, 0
            m = np.abs(basis[L] @ seg)
            lo, hi = int(np.argmax(m[:4])), int(np.argmax(m[4:]))
            text += abc[lo * 8 + hi]
            score += (m[lo] + m[4 + hi]) / L
            pos += L
        return text, score

    total = len(card["sync"]) + card["payload_symbols"] + 7
    lo, hi = card["start_interval"]
    hits = [(decode(s, f, 6)[1], s, f) for f in (0, 1) for s in range(lo, hi + 1, 4)
            if decode(s, f, 6)[0] == card["sync"]]
    for _, s, f in sorted(hits, reverse=True):
        text, _ = decode(s, f, total)
        if text is None:
            continue
        msg, check = text[6:6 + card["payload_symbols"]], text[6 + card["payload_symbols"]:]
        value = 0
        for c in check:
            value = value * 32 + abc.index(c)
        if value == zlib.crc32(msg.encode()):
            return msg
    raise ValueError(f"no CRC match, {len(hits)} sync hits")


@puzzle("Last Logbook: Anonymous Media")
def last_logbook(obs):
    h = obs_json(obs, "headers.json")
    media = {}
    for name in ("amber", "obsidian"):
        off = Counter(c["trusted"] - c["raw"] for c in h["clock_calibration"] if c["medium"] == name).most_common(1)[0][0]
        media[name] = [(f["raw_time"] + off, f["fragment"]) for f in obs_json(obs, name + ".json")["fragments"]]
    valid = {}
    for x in h["headers"]:
        near = [[f for t, f in media[m] if abs(t - x["time"]) <= 2] for m in ("amber", "obsidian")]
        for a in near[0]:
            for b in near[1]:
                text = f"{x['id']}|{x['sequence']}|{x['time']}|{a + b}|{x['parent']}"
                if hashlib.sha256(text.encode()).hexdigest() == x["digest"]:
                    valid[x["digest"]] = (x, a + b)
    chain, cur = [], h["terminal"]
    for seq in range(h["records"] - 1, -1, -1):
        x, payload = valid[cur]
        assert x["sequence"] == seq
        chain.append((x["id"], payload))
        cur = x["parent"]
    assert cur == h["genesis"]
    chain.reverse()
    return ",".join(i for i, _ in chain) + "|" + hashlib.sha256("".join(p for _, p in chain).encode()).hexdigest()


@puzzle("Anonymous Erasure Rows")
def erasure_rows(obs):
    d = obs_json(obs)
    p, xs = d["p"], dict(d["lane_calibration"])
    stripes = {}
    for stripe, lane, value in d["packets"]:
        stripes.setdefault(stripe, []).append((xs[lane], value))
    out = []
    for s in sorted(stripes):
        c = solve_mod([[pow(x, j, p) for j in range(6)] for x, _ in stripes[s]], [v for _, v in stripes[s]], p)
        assert c is not None, "inconsistent stripe"
        out += c
    return bytes(out).decode("ascii").rstrip("\0")


@puzzle("Lane Permutation")
def lane_permutation(obs):
    import base64
    card = obs_json(obs, "card.json")
    w = card["width"]
    cal = [(bytes.fromhex(a), bytes.fromhex(b)) for a, b in card["calibration"]]
    lanes = [base64.b64decode(next(o["base64"] for o in obs if o["name"] == f"lanes/{j}.bin").strip('"'))
             for j in range(w)]
    mapping = []
    for j in range(w):
        score = Counter((pos, o[pos] ^ e[j]) for o, e in cal for pos in range(w))
        (pos, mask), n = score.most_common(1)[0]
        assert n >= len(cal) - card["faults"], (j, n)
        mapping.append((pos, mask))
    out = bytearray(len(lanes[0]) * w)
    for j, (pos, mask) in enumerate(mapping):
        out[pos::w] = bytes(c ^ mask for c in lanes[j])
    data = bytes(out[:card["size"]])
    assert hashlib.sha256(data).hexdigest() == card["archive_sha256"]
    return data[256:304].decode("ascii")


@puzzle("Spectrum Card")
def spectrum_card(obs):
    import zlib
    import numpy as np
    card = obs_json(obs, "terminal-card.json")
    train, fs = wav_stereo(obs, "training.wav")
    rec, _ = wav_stereo(obs, "recording.wav")
    train, rec = train[:, 0], rec[:, 0]
    order, abc = card["training_symbols"], card["alphabet"]
    L = len(train) // len(order)
    factor = L / card["nominal_training_samples"]
    cands = card["nominal_frequency_candidates"]
    print(f"    training {len(train)} samples, symbol {L}, stretch {factor}")
    cache = {}

    def mags(x, pos, n):
        if n not in cache:
            cache[n] = np.exp(-2j * np.pi * np.outer([f / factor for f in cands], np.arange(n)) / fs)
        return np.abs(cache[n] @ x[pos:pos + n]) / n

    book = {}
    for i, sym in enumerate(order):
        m = mags(train, i * L, L)
        pair = tuple(sorted(int(k) for k in np.argsort(m)[-2:]))
        assert pair not in book, "training pairs collide"
        book[pair] = sym
    pairs, syms = np.array(list(book)), list(book.values())

    def decode(start, lens, count):
        text, pos, score = "", start, 0.0
        for i in range(count):
            n = lens[i % 2]
            if pos + n > len(rec):
                return None, 0
            m = mags(rec, pos, n)
            s = m[pairs[:, 0]] + m[pairs[:, 1]]
            k = int(np.argmax(s))
            text += syms[k]
            score += s[k]
            pos += n
        return text, score

    sync = card["sync"]
    total = len(sync) + card["payload_symbols"] + 7
    hits = []
    for d in card["actual_duration_delta_candidates"]:
        for short in (L, L - d, L - d // 2):
            for lens in ((short, short + d), (short + d, short)):
                for start in range(card["start_interval"][0], card["start_interval"][1] + 1, 4):
                    text, score = decode(start, lens, len(sync))
                    if text == sync:
                        hits.append((score, start, lens))
    for _, start, lens in sorted(hits, reverse=True):
        text, _ = decode(start, lens, total)
        if text is None:
            continue
        msg, check = text[len(sync):-7], text[-7:]
        value = 0
        for c in check:
            value = value * 32 + abc.index(c)
        if value == zlib.crc32(msg.encode()):
            print(f"    main recording: start {start}, durations {lens}")
            table = {s: p for p, s in book.items()}
            return msg + "|" + ",".join(f"{cands[table[c][0]]}/{cands[table[c][1]]}" for c in abc)
    raise ValueError(f"no CRC match, {len(hits)} sync hits")


def b64_files(obs, prefix):
    import base64
    return [base64.b64decode(o["base64"].strip('"')) for o in obs if o["name"].startswith(prefix)]


@puzzle("Erased Stripes")
def erased_stripes(obs):
    import zlib
    card = obs_json(obs, "card.json")
    if isinstance(card, str):
        card = json.loads(card)
    n, bl = card["data_lanes"], card["block_bytes"]
    stripes = {}
    for raw in b64_files(obs, "shards/"):
        if len(raw) == 3 + bl + 4 and zlib.crc32(raw[:-4]) == int.from_bytes(raw[-4:], "big"):
            stripes.setdefault(int.from_bytes(raw[:2], "big"), {})[raw[2]] = raw[3:-4]
    data = b""
    for s in sorted(stripes):
        lanes = stripes[s]
        missing = [i for i in range(n + 1) if i not in lanes]
        assert len(missing) <= 1, missing
        if missing:
            x = bytes(bl)
            for blk in lanes.values():
                x = bytes(a ^ b for a, b in zip(x, blk))
            lanes[missing[0]] = x
        data += b"".join(lanes[i] for i in range(n))
    data = data[:card["size"]]
    assert hashlib.sha256(data).hexdigest() == card["archive_sha256"]
    return data[256:304].decode("ascii")


@puzzle("Archive of Echoes: Broken Directory")
def broken_directory(obs):
    import struct, zlib
    card = obs_json(obs, "directory-card.json")
    if isinstance(card, str):
        card = json.loads(card)
    blocks = {}  # (ordinal, parent_tag) -> {(crc, plain)}
    for raw in b64_files(obs, "fragments/"):
        for rev in "AB":
            if rev == "A":
                parent, ordinal, ln, crc = struct.unpack("<BBHI", raw[:8])
            else:
                crc, ordinal, parent, ln = struct.unpack(">IBBH", raw[:8])
            body = bytes(c ^ ((parent ^ ordinal * 29) & 255) for c in raw[8:])
            if ln != len(body) or ln % 2:
                continue
            counts, values = (body[0::2], body[1::2]) if rev == "A" else (body[1::2], body[0::2])
            if 0 in counts:
                continue
            prev, out = 0, bytearray()
            for c, v in zip(counts, values):
                for _ in range(c):
                    prev ^= v
                    out.append(prev)
            if zlib.crc32(out) == crc:
                blocks.setdefault((ordinal, parent), set()).add((crc, bytes(out)))

    def walk(i, tag, acc):
        for crc, plain in blocks.get((i % 8, tag), ()):
            data = acc + plain
            if i + 1 == card["blocks"]:
                if crc == card["terminal_crc32"] and hashlib.sha256(data).hexdigest() == card["archive_sha256"]:
                    return data
            else:
                found = walk(i + 1, crc & 255, data)
                if found:
                    return found
        return None

    return walk(0, 0, b"").decode("utf-8")


@puzzle("Eight-Lane Stegogram")
def stegogram(obs):
    d = obs_json(obs)
    probes = d["probes"]
    wiring = []
    for i in range(8):  # logical bit i comes from physical bit j, possibly inverted
        score = lambda jf: sum((a >> i & 1) == ((b >> jf[0] & 1) ^ jf[1]) for a, b in probes)
        wiring.append(max(((j, f) for j in range(8) for f in (0, 1)), key=score))
    assert sorted(j for j, _ in wiring) == list(range(8)), wiring
    nibbles = []
    for b in d["channel"]:
        v = sum(((b >> j & 1) ^ f) << i for i, (j, f) in enumerate(wiring))
        syndrome = 0
        for pos in range(1, 8):
            if v >> (pos - 1) & 1:
                syndrome ^= pos
        if syndrome:
            v ^= 1 << (syndrome - 1)
        nibbles.append(sum((v >> (p - 1) & 1) << (3 - k) for k, p in enumerate((3, 5, 6, 7))))
    return bytes(a << 4 | b for a, b in zip(nibbles[::2], nibbles[1::2])).decode("ascii")


@puzzle("Sequence Alignment")
def alignment(obs):
    d = obs_json(obs)
    a, b, sub, dele, ins = d["first"], d["second"], d["substitution"], d["deletion"], d["insertion"]
    n, m = len(a), len(b)
    best = [[0] * (m + 1) for _ in range(n + 1)]
    step = [[""] * (m + 1) for _ in range(n + 1)]
    for i in range(n, -1, -1):
        for j in range(m, -1, -1):
            opts = []
            if i < n:
                opts.append((dele[a[i]] + best[i + 1][j], "D"))
            if j < m:
                opts.append((ins[b[j]] + best[i][j + 1], "I"))
            if i < n and j < m:
                opts.append((sub[a[i]][b[j]] + best[i + 1][j + 1], "M"))
            if opts:
                best[i][j], step[i][j] = min(opts)
    i = j = 0
    ops = ""
    while i < n or j < m:
        o = step[i][j]
        ops += o
        i += o in "DM"
        j += o in "IM"
    return f"{best[0][0]}|{ops}"


@puzzle("Textile Codec")
def textile_codec(obs):
    import zlib
    card, cal = obs_json(obs, "archive-card.json"), obs_json(obs, "codec-calibration.json")
    table = [None] * len(cal["possible_characters"])
    for w in cal["witnesses"]:
        v, n = Counter(w["observations"]).most_common(1)[0]
        assert n >= 3
        table[w["index"]] = v
    assert sorted(table) == sorted(cal["possible_characters"])
    blocks = {}
    for raw in b64_files(obs, "weaves/"):
        crc, size, parent = int.from_bytes(raw[:4], "big"), int.from_bytes(raw[4:6], "big"), raw[6]
        runs = raw[7:]
        if len(runs) % 2 or 0 in runs[0::2] or sum(runs[0::2]) != size or any(i >= len(table) for i in runs[1::2]):
            continue
        mtf, last = table[:], []
        for count, idx in zip(runs[0::2], runs[1::2]):
            for _ in range(count):
                c = mtf.pop(idx)
                mtf.insert(0, c)
                last.append(c)
        order = sorted(range(size), key=lambda i: (last[i], i))
        for primary in range(size):
            i, out = order[primary], bytearray()
            for _ in range(size):
                out.append(last[i])
                i = order[i]
            if zlib.crc32(out) == crc:
                blocks.setdefault((int(out[:2]), parent), set()).add((crc, bytes(out)))
                break

    def walk(i, tag, msg, full):
        for crc, plain in blocks.get((i, tag), ()):
            m, f = msg + plain[3:], full + plain
            if i + 1 == card["parts"]:
                ok = card["archive_sha256"] in (hashlib.sha256(m).hexdigest(), hashlib.sha256(f).hexdigest())
                if ok and crc == card["terminal_crc32"]:
                    return m
            else:
                found = walk(i + 1, crc & 255, m, f)
                if found:
                    return found
        return None

    first = next(t for (i, t) in blocks if i == 0)
    return walk(0, first, b"", b"").decode("ascii")


@puzzle("Residue Chronicle")
def residue_chronicle(obs):
    import itertools, math
    cal, cap = obs_json(obs, "channel-calibration.json"), obs_json(obs, "captures.json")
    model = {}
    for c in cal["channels"]:
        p, vec = c["modulus"], c["test_vectors"]
        need = len(vec) - cal["faults_per_channel"]
        for (x1, y1), (x2, y2) in itertools.combinations(vec, 2):
            if (x1 - x2) % p == 0:
                continue
            g = (y1 - y2) * pow(x1 - x2, -1, p) % p
            b = (y1 - g * x1) % p
            if g and sum((g * x + b - y) % p == 0 for x, y in vec) >= need:
                model[c["channel"]] = (p, g, b)
                break
    res = []
    for r in cap["records"]:
        p, g, b = model[r["channel"]]
        res.append((r["channel"], p, (r["captured"] - b) * pow(g, -1, p) % p))
    for bad in itertools.combinations(range(len(res)), cap["faults"]):
        good = [r for i, r in enumerate(res) if i not in bad]
        x, m = 0, 1
        for _, p, v in good:
            x += m * ((v - x) * pow(m, -1, p) % p)
            m *= p
            if x >> cap["bit_limit"]:
                break
        else:
            if hashlib.sha256(x.to_bytes(19, "big")).hexdigest() == cap["sha256"]:
                return f"{x}|" + ",".join(sorted(res[i][0] for i in bad))
    raise ValueError("no consistent integer")


@puzzle("Resonance Kernel")
def resonance_kernel(obs):
    import random, zlib
    d, ring = obs_json(obs, "impulse-calibration.json"), obs_json(obs, "shuffled-ring.json")
    n, p, trials = d["kernel_length"], 1000003, d["trials"]
    lo, hi = d["coefficient_range"]
    rng, model = random.Random(1), None
    signed = lambda v: v if v <= p // 2 else v - p
    while model is None:
        pick = rng.sample(trials, n)
        sol = solve_mod([x[1:] + [1] for x, _ in pick], [(y - x[0]) % p for x, y in pick], p)
        if sol is None:
            continue
        s = [signed(v) for v in sol]
        if all(lo <= c <= hi for c in s[:-1]) and d["bias_range"][0] <= s[-1] <= d["bias_range"][1]:
            good = sum(x[0] + sum(c * v for c, v in zip(s[:-1], x[1:])) + s[-1] == y for x, y in trials)
            if good >= len(trials) - d["faults"]:
                model = s
    coeff, bias = [1] + model[:-1], model[-1]
    y = ring["samples"]
    for rot in range(len(y)):
        hist = list(ring["history_oldest_first"])
        msg = []
        for v in y[rot:] + y[:rot]:
            x = v - bias - sum(coeff[k] * hist[-k] for k in range(1, n))
            if not 0 <= x < 128:
                break
            hist.append(x)
            msg.append(x)
        else:
            if zlib.crc32(bytes(msg)) == ring["message_crc32"]:
                return bytes(msg).decode() + "|" + ",".join(map(str, coeff + [bias]))
    raise ValueError("no rotation matches")


@puzzle("Broken Telegraph: Lost Codebook")
def broken_telegraph(obs):
    import itertools, zlib
    d = obs_json(obs)
    known = {c: l for c, l in d["partial_lengths"].items() if l}
    missing = sorted(c for c, l in d["partial_lengths"].items() if not l)
    lanes, total = d["lanes"], len(d["transmitted_bits"])
    tx = [int(b) for b in d["transmitted_bits"]]
    order = [i for k in range(lanes) for i in range(k, total, lanes)]  # tx position -> original position
    bursts = [[(s, ln) for ln in d["burst_lengths"] for s in range(a, b - ln + 1)] for a, b in d["burst_windows"]]
    size = d["plaintext_length"]
    for lengths in set(itertools.permutations(d["erased_length_multiset"])):
        table = dict(known, **dict(zip(missing, lengths)))
        if sum(2.0 ** -l for l in table.values()) > 1:
            continue
        codes, code, prev = {}, 0, 0
        for ln, ch in sorted((l, c) for c, l in table.items()):
            code <<= ln - prev
            codes[(ln, code)] = ch
            code, prev = code + 1, ln
        longest = max(table.values())
        for b1, b2 in itertools.product(*bursts):
            fixed = tx[:]
            for s, ln in (b1, b2):
                for i in range(s, s + ln):
                    fixed[i] ^= 1
            bits = [0] * total
            for i, pos in enumerate(order):
                bits[pos] = fixed[i]
            out, value, ln = [], 0, 0
            for bit in bits:
                value, ln = value << 1 | bit, ln + 1
                ch = codes.get((ln, value))
                if ch:
                    out.append(ch)
                    value = ln = 0
                    if len(out) > size:
                        break
                elif ln >= longest:
                    break
            else:
                text = "".join(out)
                if ln == 0 and len(text) == size and zlib.crc32(text.encode()) == d["crc32"]:
                    return (f"{text}|{b1[0]}:{b1[1]},{b2[0]}:{b2[1]}|"
                            + ",".join(f"{c}:{table[c]}" for c in missing))
    raise ValueError("no decoding")


@puzzle("Postfix Scriptorium")
def postfix(obs):
    import itertools, zlib
    d = obs_json(obs)
    ops = {"ADD": lambda a, b: (a + b) & 255, "SUB": lambda a, b: (a - b) & 255, "MUL": lambda a, b: a * b & 255,
           "XOR": lambda a, b: a ^ b, "ROL": lambda a, b: (a << (b % 8) | a >> (8 - b % 8)) & 255,
           "MIX": lambda a, b: (3 * a + 5 * b) & 255}

    def run(expr, table):
        stack = []
        for t in expr:
            if isinstance(t, str):
                b, a = stack.pop(), stack.pop()
                stack.append(ops[table[t]](a, b))
            else:
                stack.append(t)
        return stack[-1]

    for perm in itertools.permutations(ops):
        table = dict(zip(d["operators"], perm))
        if sum(run(c["expression"], table) == c["result"] for c in d["calibration"]) >= len(d["calibration"]) - d["faults"]:
            msg = bytes(run(e, table) for e in d["program"])
            if zlib.crc32(msg) == d["crc32"]:
                return msg.decode() + "|" + ",".join(f"{t}:{table[t]}" for t in sorted(table))
    raise ValueError("no operator mapping")


@puzzle("Adjacent Powers")
def adjacent_powers(obs):
    d = obs_json(obs)
    inverse = {c: b for _, b, c in d["probes"]}
    assert len(inverse) == len(d["probes"])
    return ",".join(str(inverse[t]) for t in d["target"])


@puzzle("Sheared Codebook")
def sheared_codebook(obs):
    import zlib
    cap, cal = obs_json(obs, "capture.json"), obs_json(obs, "codebook-calibration.json")

    def encode(n):
        w = [0] * 7
        for k, p in enumerate((3, 5, 6, 7)):
            w[p - 1] = n >> (3 - k) & 1
        for p in (1, 2, 4):
            w[p - 1] = sum(w[i - 1] for i in (3, 5, 6, 7) if i & p) & 1
        return w

    train = [(encode(n), o) for n, o in cal["training"]]
    wiring = []
    for j in range(7):
        score = lambda cp: sum(c[cp[0]] ^ cp[1] == o[j] for c, o in train)
        wiring.append(max(((c, p) for c in range(7) for p in (0, 1)), key=score))
    assert sorted(c for c, _ in wiring) == list(range(7)), wiring
    words = cap["word_count"]
    stream = {tag: cap["bits"][i * words:(i + 1) * words] for i, tag in enumerate(cap["planes"])}
    plane = {t["actual_plane"]: stream[t["tag"]] for t in cal["plane_tags"]}
    nibbles = []
    for i in range(words):
        w = [0] * 7
        for j, (c, pol) in enumerate(wiring):
            w[c] = int(plane[j][i]) ^ pol
        syndrome = 0
        for pos in range(1, 8):
            if w[pos - 1]:
                syndrome ^= pos
        if syndrome:
            w[syndrome - 1] ^= 1
        nibbles.append(sum(w[p - 1] << (3 - k) for k, p in enumerate((3, 5, 6, 7))))
    data = bytes(a << 4 | b for a, b in zip(nibbles[::2], nibbles[1::2]))
    assert zlib.crc32(data[:-4]) == int.from_bytes(data[-4:], "big"), data
    return (data[:-4].decode() + "|" + ",".join(str(c) for c, _ in wiring) + "|"
            + "".join(str(p) for _, p in wiring))


@puzzle("Fragment Pool")
def fragment_pool(obs):
    import itertools, struct, zlib
    d = obs_json(obs)
    pool = {}
    for h in d["pages"]:
        raw = bytes.fromhex(h)
        if zlib.crc32(raw[:-4]) != struct.unpack("<I", raw[-4:])[0]:
            continue
        fid, idx, count = struct.unpack("<IBB", raw[:6])
        pool.setdefault((fid, count), {}).setdefault(idx, set()).add(raw[6:-4])
    frames = {}
    for (fid, count), parts in pool.items():
        if len(parts) != count:
            continue
        for combo in itertools.product(*[parts[i] for i in range(count)]):
            f = b"".join(combo)
            if len(f) != 2 + 12 + 8 + 12 + 4 or zlib.crc32(f[:-4]) != struct.unpack("<I", f[-4:])[0]:
                continue
            digest = f[22:34]
            if hashlib.blake2s(f[:22], digest_size=12).digest() == digest:
                frames[digest] = (struct.unpack("<H", f[:2])[0], f[2:14], f[14:22])
    cur, chain = bytes.fromhex(d["terminal"]), []
    while cur != bytes(12):
        seq, parent, payload = frames[cur]
        chain.append(payload)
        cur = parent
    return b"".join(reversed(chain)).decode("ascii")


@puzzle("Transposed Bitplanes")
def transposed_bitplanes(obs):
    import base64, struct
    card = obs_json(obs, "card.json")
    wiring = []  # exported bit j = source bit i ^ pol
    for j in range(card["planes"]):
        score = lambda ip: sum((a >> ip[0] & 1) ^ ip[1] == (b >> j & 1) for a, b in card["samples"])
        wiring.append(max(((i, p) for i in range(8) for p in (0, 1)), key=score))
    assert sorted(i for i, _ in wiring) == list(range(8)), wiring
    planes = []
    for j in range(card["planes"]):
        raw = base64.b64decode(next(o["base64"] for o in obs if o["name"] == f"planes/{j}.rle").strip('"'))
        bits = []
        for off in range(0, len(raw), 5):
            bit, count = struct.unpack("<BI", raw[off:off + 5])
            bits += [bit] * count
        planes.append(bits)
    data = bytes(sum((planes[j][k] ^ pol) << i for j, (i, pol) in enumerate(wiring)) for k in range(card["size"]))
    assert hashlib.sha256(data).hexdigest() == card["archive_sha256"]
    return data[256:304].decode("ascii")


@puzzle("Parity Cathedral: Twin Choirs")
def parity_cathedral(obs):
    d = obs_json(obs)
    p, k = d["modulus"], d["degree_each"] + 1
    rows = [(r["x"], sum(r["unordered_pair"]) % p, r["unordered_pair"][0] * r["unordered_pair"][1] % p)
            for r in d["rows"] if r["unordered_pair"]]
    s = berlekamp_welch([(x, a) for x, a, _ in rows], k, p)
    good = [r for r in rows if poly_eval(s, r[0], p) == r[1]]
    bad = sorted(r[0] for r in rows if poly_eval(s, r[0], p) != r[1])
    assert len(bad) == d["bad_pairs"], bad
    prod = berlekamp_welch([(x, m) for x, _, m in good], 2 * k - 1, p)
    sq = [0] * (2 * k - 1)
    for i in range(k):
        for j in range(k):
            sq[i + j] = (sq[i + j] + s[i] * s[j]) % p
    disc = [(a - 4 * b) % p for a, b in zip(sq, prod)]
    diff = [0] * k
    diff[-1] = next(r for r in range(1, p) if r * r % p == disc[-1])
    inv = pow(2 * diff[-1], -1, p)
    for t in range(k - 2, -1, -1):
        deg = t + k - 1
        known = sum(diff[i] * diff[deg - i] for i in range(t + 1, k - 1))
        diff[t] = (disc[deg] - known) * inv % p
    half = pow(2, -1, p)
    a = [(x + y) * half % p for x, y in zip(s, diff)]
    b = [(x - y) * half % p for x, y in zip(s, diff)]
    for x, _, m in good:
        assert poly_eval(a, x, p) * poly_eval(b, x, p) % p == m
    lo, hi = sorted([a, b])
    return "|".join(",".join(map(str, v)) for v in (lo, hi, bad))


@puzzle("Carved Record Trail")
def carved_records(obs):
    import base64, zlib
    d = obs_json(obs)
    img = base64.b64decode(d["image"])
    found, i = {}, img.find(bytes.fromhex("9d5352"))
    while i >= 0:
        head = img[i + 3:i + 26]  # seq2 nonce4 parent16 len1
        if len(head) == 23:
            end = i + 26 + head[22]
            digest, crc = img[end:end + 16], img[end + 16:end + 20]
            if (len(crc) == 4 and hashlib.sha256(img[i + 3:end]).digest()[:16] == digest
                    and zlib.crc32(img[i + 3:end + 16]) == int.from_bytes(crc, "big")):
                found[digest] = (head[6:22], img[i + 26:end])
        i = img.find(bytes.fromhex("9d5352"), i + 1)
    cur, chain = bytes.fromhex(d["terminal"]), []
    while cur != bytes(16):
        cur, payload = found[cur]
        chain.append(payload)
    return b"".join(reversed(chain)).decode("ascii")


@puzzle("Affine Transport")
def affine_transport(obs):
    import base64
    card = obs_json(obs, "card.json")
    enc = base64.b64decode(next(o["base64"] for o in obs if o["name"] == "capture.bin").strip('"'))
    cal = card["calibration"]
    mul, bias = max(((m, b) for m in range(1, 256, 2) for b in range(256)),
                    key=lambda mb: sum((mb[0] * x + mb[1]) % 256 == y for x, y in cal))
    assert sum((mul * x + bias) % 256 == y for x, y in cal) >= len(cal) - card["faults"]
    inv, prev, out = pow(mul, -1, 256), card["initial_feedback"], bytearray()
    for c in enc:
        out.append((c - bias) * inv % 256 ^ prev)
        prev = c
    data = bytes(out[:card["size"]])
    assert hashlib.sha256(data).hexdigest() == card["archive_sha256"]
    return data[256:304].decode("ascii")


@puzzle("Binary Lattice")
def binary_lattice(obs):
    import random
    d = obs_json(obs)
    w, traces, rng = d["width"], d["traces"], random.Random(1)
    rows = [[(x >> i) & 1 for i in range(w)] + [1] for x, _ in traces]
    model = []
    for j in range(w):
        out = [(y >> j) & 1 for _, y in traces]
        while True:
            pick = rng.sample(range(len(traces)), w + 8)
            sol = solve_mod([rows[i] for i in pick], [out[i] for i in pick], 2)
            if sol is None:
                continue
            good = sum(sum(a & b for a, b in zip(rows[i], sol)) & 1 == out[i] for i in range(len(traces)))
            if good >= len(traces) - d["max_faults_per_output_bit"]:
                model.append(sol)
                break
    result = []
    for y in d["capture"]:
        x = solve_mod([m[:w] for m in model], [((y >> j) & 1) ^ m[w] for j, m in enumerate(model)], 2)
        result.append(sum(b << i for i, b in enumerate(x)))
    return ",".join(f"{v:05x}" for v in result)


@puzzle("Stripe Morgue")
def stripe_morgue(obs):
    import base64, zlib
    card = obs_json(obs, "rack-card.json")
    p, k, tl, cols = card["field"], card["degree"] + 1, card["classification_tag_bytes"], card["value_columns"]
    groups, bad, chunks = {}, [], {}
    for o in obs:
        if not o["name"].startswith("shards/"):
            continue
        raw = base64.b64decode(o["base64"].strip('"'))
        sid = o["name"].split("/")[1].rsplit(".", 1)[0]
        vals = [int.from_bytes(raw[tl + 1 + 2 * i:tl + 3 + 2 * i], "big") for i in range(cols)]
        groups.setdefault(raw[:tl], []).append((sid, raw[tl], vals))
    for tag, shards in groups.items():
        polys = [berlekamp_welch([(x, v[c]) for _, x, v in shards], k, p) for c in range(cols)]
        wrong = [sid for sid, x, v in shards if any(poly_eval(polys[c], x, p) != v[c] for c in range(cols))]
        assert len(wrong) == card["corrupt_per_group"], (tag, wrong)
        bad += wrong
        frame = bytes(polys[c][r] for r in range(k) for c in range(cols))
        n = frame[1]
        assert zlib.crc32(frame[:2 + n]) == int.from_bytes(frame[2 + n:6 + n], "big")
        chunks[frame[0]] = frame[2:2 + n]
    assert sorted(chunks) == list(range(len(chunks)))
    return b"".join(chunks[i] for i in sorted(chunks)).decode("ascii") + "|" + ",".join(sorted(bad))


@puzzle("Overlapping Export")
def overlapping_export(obs):
    d = obs_json(obs)
    source = {}
    for start, rot, frag in d["records"]:
        r = rot % len(frag)
        original = frag[-r:] + frag[:-r] if r else frag
        for i, v in enumerate(original):
            assert source.setdefault((start + i) % 101, v) == v, "overlap mismatch"
    return ",".join(str(source[i]) for i in d["indices"])


@puzzle("Drifted Public Clocks")
def drifted_clocks(obs):
    import itertools
    from fractions import Fraction
    d = obs_json(obs)
    points = {}
    for ch, tick, local in d["tie_points"]:
        points.setdefault(ch, []).append((tick, local))
    models = {}
    for ch, pts in points.items():
        best = (0, None)
        for (x1, y1), (x2, y2), (x3, y3) in itertools.combinations(pts, 3):
            if len({x1, x2, x3}) < 3:
                continue
            s1, s2 = Fraction(y2 - y1, x2 - x1), Fraction(y3 - y2, x3 - x2)
            a = (s2 - s1) / (x3 - x1)
            b = s1 - a * (x1 + x2)
            c = y1 - a * x1 * x1 - b * x1
            if a <= 0 or any(v.denominator != 1 for v in (a, b, c)):
                continue
            a, b, c = int(a), int(b), int(c)
            n = sum(a * x * x + b * x + c == y for x, y in pts)
            if n > best[0]:
                best = (n, (a, b, c))
            if n > len(pts) // 2:
                break
        models[ch] = best[1]
    out = []
    for ch, local in d["targets"]:
        a, b, c = models[ch]
        hits = [t for t in range(100000) if a * t * t + b * t + c == local]
        assert len(hits) == 1, (ch, local, hits)
        out.append(str(hits[0]))
    return ",".join(out)


@puzzle("Causal Order")
def causal_order(obs):
    import itertools, zlib
    d = obs_json(obs)
    before = d["precedence"]
    options = []
    for g in d["groups"]:
        members = sorted(g["members"])
        opts = []
        for slots in itertools.permutations(range(24), 3):
            last = g["slot_sum"] - sum(slots)
            pos = slots + (last,)
            if not 0 <= last < 24 or last in slots or sum(r * s for r, s in enumerate(pos, 1)) != g["weighted"]:
                continue
            place = dict(zip(members, pos))
            if all(place[a] < place[b] for a, b in before if a in place and b in place):
                opts.append(place)
        options.append(opts)
    solutions = []

    def search(place, used, left):
        if not left:
            seq = ",".join(sorted(place, key=place.get))
            if zlib.crc32(seq.encode()) == d["order_crc32"]:
                solutions.append(seq)
            return
        fits = {g: [o for o in options[g] if used.isdisjoint(o.values())
                    and all({**place, **o}[a] < {**place, **o}[b] for a, b in before
                            if (a in o or b in o) and (a in place or a in o) and (b in place or b in o))]
                for g in left}
        g = min(fits, key=lambda i: len(fits[i]))
        for o in fits[g]:
            search({**place, **o}, used | set(o.values()), left - {g})

    search({}, set(), frozenset(range(len(options))))
    assert len(set(solutions)) == 1, len(solutions)
    return solutions[0]


@puzzle("Feedback Alphabet")
def feedback_alphabet(obs):
    d = obs_json(obs)
    p, want = 251, d["answer_sha256"]
    for mi, ci in ((0, 1), (1, 0)):
        for period in range(5, 11):
            for a in range(p):
                cols = [Counter() for _ in range(period)]
                for probe in d["probes"]:
                    m, c = probe[mi], probe[ci]
                    for i in range(1, len(m)):
                        cols[i % period][(c[i] - m[i] - a * c[i - 1]) % p] += 1
                wrong = sum(sum(col.values()) - col.most_common(1)[0][1] for col in cols)
                if wrong > 2:
                    continue
                key = [col.most_common(1)[0][0] for col in cols]
                ivs = range(p)
                if a:
                    seen = Counter((pr[ci][0] - pr[mi][0] - key[0]) * pow(a, -1, p) % p for pr in d["probes"])
                    ivs = [seen.most_common(1)[0][0]]
                for iv in ivs:
                    prev, out = iv, []
                    for i, c in enumerate(d["target"]):
                        out.append((c - key[i % period] - a * prev) % p)
                        prev = c
                    if max(out) < 128 and hashlib.sha256(bytes(out)).hexdigest() == want:
                        return bytes(out).decode("ascii")
    raise ValueError("no key")
