"""Solvers for record 8 puzzle types."""
import hashlib
import json


def affine_transport(header, files):
    d = json.loads(files["card.json"])
    stream = files["capture.bin"]
    score, a, b = max((sum((a * x + b) % 256 == y for x, y in d["calibration"]), a, b)
                      for a in range(1, 256, 2) for b in range(256))
    assert score == len(d["calibration"]) - d["faults"]
    inv = pow(a, -1, 256)
    prev = bytes([d["initial_feedback"]]) + stream[:-1]
    data = bytes((inv * (c - b) % 256) ^ p for c, p in zip(stream, prev))
    assert hashlib.sha256(data).hexdigest() == d["archive_sha256"]
    return data[256:304].decode("ascii")


def read_ppm(blob):
    magic, w, h, depth, pixels = blob.split(maxsplit=3)[0], *blob.split(b"\n", 3)[1].split(), 0, None
    head = blob.split(b"\n", 3)
    assert magic == b"P6" and head[2] == b"255"
    w, h = int(w), int(h)
    data = head[3]
    assert len(data) == w * h * 3
    return [[tuple(data[(y * w + x) * 3:(y * w + x) * 3 + 3]) for x in range(w)] for y in range(h)]


def edges(img):
    """Top, right, bottom, left - non-corner pixels read clockwise."""
    n = len(img)
    top = [img[0][x] for x in range(1, n - 1)]
    right = [img[y][n - 1] for y in range(1, n - 1)]
    bottom = [img[n - 1][x] for x in range(n - 2, 0, -1)]
    left = [img[y][0] for y in range(n - 2, 0, -1)]
    return [top, right, bottom, left]


def mosaic(header, files):
    card = json.loads(files["mural-card.json"])
    size, limit = card["size"], card["threshold"]
    tiles = {name.split("/")[1][:-4]: edges(read_ppm(blob))
             for name, blob in files.items() if name.startswith("tiles/")}
    # oriented[(tile, k)] = edges after k clockwise quarter turns
    oriented = {(t, k): [e[(side - k) % 4] for side in range(4)] for t, e in tiles.items() for k in range(4)}
    dark = {key: tuple(all(max(p) <= 6 for p in edge) for edge in es) for key, es in oriented.items()}

    def dist(a, b):
        return sum(abs(x - y) for p, q in zip(a, reversed(b)) for x, y in zip(p, q))

    right_of, below = {}, {}
    for key, es in oriented.items():
        right_of[key] = {o for o, f in oriented.items()
                         if o[0] != key[0] and not dark[key][1] and not dark[o][3] and dist(es[1], f[3]) <= limit}
        below[key] = {o for o, f in oriented.items()
                      if o[0] != key[0] and not dark[key][2] and not dark[o][0] and dist(es[2], f[0]) <= limit}
    cells = {}
    for r in range(size):
        for c in range(size):
            border = (r == 0, c == size - 1, r == size - 1, c == 0)
            cells[r, c] = {k for k in oriented if dark[k] == border}
    cells[0, 0] = {k for k in cells[0, 0] if k[0] == card["anchor"]}
    solutions = []

    def search(domains, chosen):
        if len(solutions) > 1:
            return
        if len(chosen) == size * size:
            solutions.append(dict(chosen))
            return
        cell = min((c for c in domains if c not in chosen), key=lambda c: len(domains[c]))
        r, c = cell
        for key in domains[cell]:
            new = {}
            for other, dom in domains.items():
                if other == cell or other in chosen:
                    new[other] = dom
                    continue
                dom = {o for o in dom if o[0] != key[0]}
                if other == (r, c + 1):
                    dom &= right_of[key]
                elif other == (r + 1, c):
                    dom &= below[key]
                elif other == (r, c - 1):
                    dom = {o for o in dom if key in right_of[o]}
                elif other == (r - 1, c):
                    dom = {o for o in dom if key in below[o]}
                if not dom:
                    break
                new[other] = dom
            else:
                chosen[cell] = key
                search(new, chosen)
                del chosen[cell]

    search(cells, {})
    assert len(solutions) == 1, len(solutions)
    return ",".join("%s:%d" % solutions[0][r, c] for r in range(size) for c in range(size))


SOLVERS = {"Affine Transport": affine_transport, "Mosaic of Salt: Damaged Tesserae": mosaic}
