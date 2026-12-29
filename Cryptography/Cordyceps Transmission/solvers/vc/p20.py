"""Note 20: undo the triangular integer updates cell[i] += c * cell[j]^2 in reverse order."""
import hashlib


def solve(page):
    d = page["evidence"][0]["json"]
    cells = [int(v) for v in d["terminal"]]
    for i, j, c in reversed(d["operations"]):
        assert i != j
        cells[i] -= c * cells[j] ** 2
    text = ",".join(map(str, cells))
    assert hashlib.sha256(text.encode()).hexdigest() == d["answer_sha256"], text
    return text
