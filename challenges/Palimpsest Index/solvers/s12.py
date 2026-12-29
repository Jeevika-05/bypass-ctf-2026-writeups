"""Solvers for record 12 puzzle types."""
import base64
import collections
import hashlib
import json
import zlib


def subset_transcript(header, files):
    d = json.loads(files["observations.json"])
    w, total, check = d["weights"], d["sum"], d["check"]
    n, half = len(w), len(w) // 2

    def sums(start, stop):
        out = [(0, 0, 0, ())]
        for i in range(start, stop):
            out += [(s + w[i], c + (i + 1) ** 3, k + 1, idx + (i,)) for s, c, k, idx in out]
        return out

    left = collections.defaultdict(list)
    for s, c, k, idx in sums(0, half):
        left[s, c, k].append(idx)
    found = [a + idx for s, c, k, idx in sums(half, n) for a in left.get((total - s, check - c, 15 - k), [])]
    assert len(found) == 1, found
    return ",".join(map(str, found[0]))


def reordered_alphabet(header, files):
    card = json.loads(files["card.json"])
    standard = {}
    for ex in card["examples"]:
        std = base64.b32encode(bytes.fromhex(ex["raw"])).decode().rstrip("=")
        assert len(std) == len(ex["encoded"])
        for custom, s in zip(ex["encoded"], std):
            assert standard.setdefault(custom, s) == s
    good = {}
    for r in json.loads(files["records.json"]):
        if zlib.crc32(r["content"].encode()) == r["crc32"]:
            assert good.setdefault(r["order"], r["content"]) == r["content"]
    text = "".join(standard[ch] for k in sorted(good) for ch in good[k])
    data = base64.b32decode(text + "=" * (-len(text) % 8))
    assert len(data) == card["size"] and hashlib.sha256(data).hexdigest() == card["archive_sha256"]
    return data[256:304].decode("ascii")


SOLVERS = {"Subset Transcript": subset_transcript, "Reordered Alphabet": reordered_alphabet}
