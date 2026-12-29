"""Solvers for record 14 puzzle types."""
import hashlib
import itertools
import json
import struct
import zlib


def unglossed_register(header, files):
    d = json.loads(files["compound-lexicon.json"])
    target = json.loads(files["long-inscription.json"])
    lo, hi = d["minimum_lexeme_length"], d["maximum_lexeme_length"]
    examples = [(e["gloss"], e["encoded"]) for e in d["examples"]]

    def extend(book, symbol, word):
        if symbol in book:
            return book if book[symbol] == word else None
        for other in book.values():
            if other.startswith(word) or word.startswith(other):
                return None
        return dict(book, **{symbol: word})

    def splits(book, gloss, encoded):
        out = []

        def walk(i, pos, current):
            if i == len(gloss):
                if pos == len(encoded):
                    out.append(current)
                return
            for n in range(lo, hi + 1):
                word = encoded[pos:pos + n]
                if len(word) != n:
                    break
                grown = extend(current, gloss[i], word)
                if grown is not None:
                    walk(i + 1, pos + n, grown)

        walk(0, 0, book)
        return out

    def search(book, pending):
        while True:
            best, rest = None, []
            for item in pending:
                options = splits(book, *item)
                if not options:
                    return None
                if len(options) == 1:
                    book = options[0]
                    continue
                rest.append(item)
                if best is None or len(options) < len(best[0]):
                    best = (options, item)
            if len(rest) == len(pending):
                break
            pending = rest
        if not pending:
            return book
        options, item = best
        for option in options:
            found = search(option, [p for p in pending if p != item])
            if found:
                return found

    book = search({}, examples)
    reverse = {w: s for s, w in book.items()}
    out, cur = [], ""
    for ch in target["encoded"]:
        cur += ch
        if cur in reverse:
            out.append(reverse[cur])
            cur = ""
    plain = "".join(out)
    assert not cur and len(plain) == target["symbol_count"] and zlib.crc32(plain.encode()) == target["crc32"]
    return plain + "|" + ",".join(book[s] for s in d["symbols"])


def erased_stripes(header, files):
    card = json.loads(files["card.json"])
    lanes, size = card["data_lanes"], card["block_bytes"]
    stripes = {}
    for name, blob in files.items():
        if name.startswith("shards/") and len(blob) == 7 + size:
            if zlib.crc32(blob[:-4]) == int.from_bytes(blob[-4:], "big"):
                stripe, lane = struct.unpack(">HB", blob[:3])
                stripes.setdefault(stripe, {})[lane] = blob[3:-4]
    assert len(stripes) == card["stripes"]
    data = b""
    for _, have in sorted(stripes.items()):
        missing = [k for k in range(lanes + 1) if k not in have]
        assert len(missing) <= 1
        if missing:
            have[missing[0]] = bytes(
                eval_xor for eval_xor in (__import__("functools").reduce(lambda a, b: a ^ b, col)
                                          for col in zip(*have.values())))
        data += b"".join(have[k] for k in range(lanes))
    data = data[:card["size"]]
    assert hashlib.sha256(data).hexdigest() == card["archive_sha256"]
    return data[256:304].decode("ascii")


SOLVERS = {"Unglossed Register": unglossed_register, "Erased Stripes": erased_stripes}
