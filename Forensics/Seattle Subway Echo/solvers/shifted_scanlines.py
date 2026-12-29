"""The second scan is the reference rotated left by symbol index + 1 (with altered pixels)."""
import hashlib


def solve(ev):
    j = ev["observations.json"]
    alpha, out = j["alphabet"], ""
    for ref, scan, _decoy in j["scans"]:
        n = len(ref)
        miss = [sum(a != b for a, b in zip(ref[(i + 1) % n:] + ref[:(i + 1) % n], scan)) for i in range(len(alpha))]
        best = min(range(len(alpha)), key=miss.__getitem__)
        assert miss[best] <= 15, miss[best]
        out += alpha[best]
    assert hashlib.sha256(out.encode()).hexdigest() == j["answer_sha256"]
    return out
