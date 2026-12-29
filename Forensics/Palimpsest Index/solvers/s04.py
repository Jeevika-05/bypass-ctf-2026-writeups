"""Solvers for record 4 puzzle types."""
import itertools
import json
import struct
import zlib


def interpolate(points, p):
    """Coefficients (constant first) of the polynomial through `points` mod p."""
    n = len(points)
    rows = [[pow(x, i, p) for i in range(n)] + list(ys) for x, ys in points]
    for c in range(n):
        piv = next(r for r in range(c, n) if rows[r][c])
        rows[c], rows[piv] = rows[piv], rows[c]
        inv = pow(rows[c][c], -1, p)
        rows[c] = [v * inv % p for v in rows[c]]
        for r in range(n):
            if r != c and rows[r][c]:
                f = rows[r][c]
                rows[r] = [(a - f * b) % p for a, b in zip(rows[r], rows[c])]
    return [rows[i][n:] for i in range(n)]


def stripe_morgue(header, files):
    card = json.loads(files["rack-card.json"])
    p, k = card["field"], card["degree"] + 1
    tag_len, cols, nbad = card["classification_tag_bytes"], card["value_columns"], card["corrupt_per_group"]
    groups = {}
    for name, blob in files.items():
        if name.startswith("shards/"):
            sid = name.split("/")[1].rsplit(".", 1)[0]
            tag, x = blob[:tag_len], blob[tag_len]
            ys = struct.unpack(">%dH" % cols, blob[tag_len + 1:])
            groups.setdefault(tag, []).append((x, ys, sid))
    chunks, bad = {}, []
    for tag, shards in groups.items():
        for subset in itertools.combinations(shards, k):
            coeffs = interpolate([(x, ys) for x, ys, _ in subset], p)
            wrong = []
            for x, ys, sid in shards:
                value = [sum(coeffs[i][j] * pow(x, i, p) for i in range(k)) % p for j in range(cols)]
                if value != list(ys):
                    wrong.append(sid)
                    if len(wrong) > nbad:
                        break
            if len(wrong) <= nbad:
                break
        else:
            raise ValueError(tag)
        data = bytes(v for row in coeffs for v in row)
        index, length = data[0], data[1]
        assert zlib.crc32(data[:2 + length]) == int.from_bytes(data[2 + length:6 + length], "big")
        chunks[index] = data[2:2 + length].decode()
        bad += wrong
    assert sorted(chunks) == list(range(len(chunks)))
    return "".join(chunks[i] for i in sorted(chunks)) + "|" + ",".join(sorted(bad))


def sable_grammar(header, files):
    """Nouns = case prefix qu(subject)/za(object) + number-marked stem; verbs = stem + 2-char tense."""
    d = json.loads(files["parallel-corpus.json"])
    nouns, verbs, tenses = {}, {}, {}

    def split(words):
        subj = [w for w in words if w.startswith("qu")]
        obj = [w for w in words if w.startswith("za")]
        verb = [w for w in words if not w.startswith(("qu", "za"))]
        assert len(subj) == len(obj) == len(verb) == 1, words
        return subj[0][2:], verb[0], obj[0][2:]

    def put(table, key, value):
        assert table.setdefault(key, value) == value, (key, value, table[key])

    for e in d["examples"]:
        s, v, o = split(e["utterance"].split())
        subj, sn, verb, obj, on, tense = e["gloss"]
        if subj != "?":
            put(nouns, s, (subj, sn))
        if obj != "?":
            put(nouns, o, (obj, on))
        if verb != "?":
            put(verbs, v[:-2], verb)
        put(tenses, v[-2:], tense)
    out = []
    for q in d["queries"]:
        q = q if isinstance(q, str) else q["utterance"]
        s, v, o = split(q.split())
        out.append("-".join((*nouns[s], verbs[v[:-2]], *nouns[o], tenses[v[-2:]])).lower())
    return "|".join(out)


SOLVERS = {"Stripe Morgue": stripe_morgue, "Sable Grammar: Fractured Dialects": sable_grammar}
