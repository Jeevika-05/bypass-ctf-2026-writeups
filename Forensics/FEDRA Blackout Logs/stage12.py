# Stage 12: F257 erasure decoding and the 7x7 tile mural
import glob, hashlib, json, os

j = json.load(open("stage12/r0/observations.json"))
P = j["p"]
xs = {lane: x for lane, x in j["lane_calibration"]}
rows = {}
for s, lane, v in j["packets"]:
    rows.setdefault(s, []).append((xs[lane], v))


def interpolate(pts):
    n = len(pts)
    M = [[pow(x, k, P) for k in range(n)] + [y] for x, y in pts]
    for c in range(n):
        r = next(r for r in range(c, n) if M[r][c])
        M[c], M[r] = M[r], M[c]
        inv = pow(M[c][c], -1, P)
        M[c] = [v * inv % P for v in M[c]]
        for r in range(n):
            if r != c and M[r][c]:
                M[r] = [(a - M[r][c] * b) % P for a, b in zip(M[r], M[c])]
    return [M[i][n] for i in range(n)]


text = bytearray()
for s in sorted(rows):
    coef = interpolate(rows[s][:6])
    assert all(sum(c * pow(x, k, P) for k, c in enumerate(coef)) % P == y for x, y in rows[s])
    text += bytes(coef)
assert hashlib.sha256(text).hexdigest() == j["answer_sha256"]
ans0 = text.decode()
print(ans0)

card = json.load(open("stage12/r1/mural-card.json"))
N, W = card["size"], 24
states = {}          # (tile, k) -> edges [top, right, bottom, left], read clockwise
for f in glob.glob("stage12/r1/*.ppm"):
    raw = open(f, "rb").read()[-3 * W * W:]
    img = [[raw[3 * (y * W + x):3 * (y * W + x) + 3] for x in range(W)] for y in range(W)]
    name = os.path.basename(f)[:-4]
    for k in range(4):
        states[name, k] = [
            [img[0][x] for x in range(1, W - 1)],
            [img[y][W - 1] for y in range(1, W - 1)],
            [img[W - 1][x] for x in range(W - 2, 0, -1)],
            [img[y][0] for y in range(W - 2, 0, -1)],
        ]
        img = [list(r) for r in zip(*img[::-1])]          # quarter turn clockwise
keys = list(states)
dark = {s: [all(v <= 6 for p in e for v in p) for e in states[s]] for s in keys}


def fits(a, side, b):
    opp = (side + 2) % 4
    if dark[a][side] or dark[b][opp]:
        return False
    total = 0
    for p, q in zip(states[a][side], reversed(states[b][opp])):
        total += abs(p[0] - q[0]) + abs(p[1] - q[1]) + abs(p[2] - q[2])
        if total > card["threshold"]:
            return False
    return True


adj = {side: {a: {b for b in keys if a[0] != b[0] and fits(a, side, b)} for a in keys} for side in (1, 2)}
adj[3] = {b: {a for a in keys if b in adj[1][a]} for b in keys}
adj[0] = {b: {a for a in keys if b in adj[2][a]} for b in keys}
cells = [(r, c) for r in range(N) for c in range(N)]
near = {(r, c): [(side, (r + dr, c + dc)) for side, (dr, dc) in enumerate(((-1, 0), (0, 1), (1, 0), (0, -1)))
                 if 0 <= r + dr < N and 0 <= c + dc < N] for r, c in cells}
domain = {}
for r, c in cells:
    outer = [r == 0, c == N - 1, r == N - 1, c == 0]
    domain[r, c] = {s for s in keys if dark[s] == outer}
domain[0, 0] = {s for s in domain[0, 0] if s[0] == card["anchor"]}


def propagate(dom, queue):
    while queue:
        cell = queue.pop()
        if len(dom[cell]) == 1:
            tile = next(iter(dom[cell]))[0]
            for other in cells:
                if other != cell:
                    new = {s for s in dom[other] if s[0] != tile}
                    if len(new) < len(dom[other]):
                        if not new:
                            return False
                        dom[other] = new
                        queue.append(other)
        for side, other in near[cell]:
            allowed = set()
            for s in dom[cell]:
                allowed |= adj[side][s]
            new = dom[other] & allowed
            if len(new) < len(dom[other]):
                if not new:
                    return False
                dom[other] = new
                queue.append(other)
    return True


solutions = []


def search(dom):
    if len(solutions) > 1:
        return
    open_cells = [c for c in cells if len(dom[c]) > 1]
    if not open_cells:
        solutions.append(",".join(f"{t}:{k}" for t, k in (next(iter(dom[c])) for c in cells)))
        return
    cell = min(open_cells, key=lambda c: len(dom[c]))
    for s in sorted(dom[cell]):
        trial = dict(dom)
        trial[cell] = {s}
        if propagate(trial, [cell]):
            search(trial)


if propagate(domain, list(cells)):
    search(domain)
assert len(solutions) == 1, len(solutions)
ans1 = solutions[0]
print(ans1)
open("prev_s13.txt", "w", newline="").write(ans0 + "\n" + ans1)
