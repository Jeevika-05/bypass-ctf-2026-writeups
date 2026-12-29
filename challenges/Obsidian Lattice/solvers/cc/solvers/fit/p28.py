"""L28: Hamming distance for each listed node pair."""


def solve(puzzle):
    d = puzzle["data"]
    return [bin(d["nodes"][a] ^ d["nodes"][b]).count("1") for a, b in d["edges"]]
