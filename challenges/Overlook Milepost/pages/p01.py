"""Note 1: 7x7 edge-matching mural with rotations."""
import base64


def ppm(raw):
    parts = raw.split(maxsplit=4)
    w, h = int(parts[1]), int(parts[2])
    pix = raw[-w*h*3:]
    return w, [[pix[3*(y*w+x):3*(y*w+x)+3] for x in range(w)] for y in range(h)]


def edges(g, w):
    n = w - 1
    return [[g[0][i] for i in range(1, n)], [g[i][n] for i in range(1, n)],
            [g[n][n-i] for i in range(1, n)], [g[n-i][0] for i in range(1, n)]]


def solve(page):
    ev = {e["name"]: e for e in page["evidence"]}
    card = ev["mural-card.json"]["json"]
    S, limit = card["size"], card["threshold"]
    names = [k for k in ev if k.startswith("tiles/")]
    ids = [k[6:-4] for k in names]
    E = [edges(*reversed(ppm(base64.b64decode(ev[k]["base64"])))) for k in names]
    dark = [[all(c <= 6 for p in e for c in p) for e in t] for t in E]
    N = len(ids)
    # oriented piece o = tile*4+k; side d (N,E,S,W) holds original side (d-k)%4
    side = [[(t, (d - k) % 4) for d in range(4)] for t in range(N) for k in range(4)]
    rev = {}
    def match(a, b):
        key = (a, b)
        if key not in rev:
            p, q = E[a[0]][a[1]], E[b[0]][b[1]][::-1]
            rev[key] = sum(abs(x - y) for u, v in zip(p, q) for x, y in zip(u, v)) <= limit
        return rev[key]
    right = [set() for _ in range(4*N)]
    down = [set() for _ in range(4*N)]
    for a in range(4*N):
        for b in range(4*N):
            if a//4 == b//4:
                continue
            x, y = side[a][1], side[b][3]
            if not dark[x[0]][x[1]] and not dark[y[0]][y[1]] and match(x, y):
                right[a].add(b)
            x, y = side[a][2], side[b][0]
            if not dark[x[0]][x[1]] and not dark[y[0]][y[1]] and match(x, y):
                down[a].add(b)
    left = [set() for _ in range(4*N)]
    up = [set() for _ in range(4*N)]
    for a in range(4*N):
        for b in right[a]:
            left[b].add(a)
        for b in down[a]:
            up[b].add(a)
    doms = []
    for r in range(S):
        for c in range(S):
            border = [r == 0, c == S-1, r == S-1, c == 0]
            doms.append({o for o in range(4*N)
                         if all(dark[side[o][d][0]][side[o][d][1]] == border[d] for d in range(4))})
    anchor = ids.index(card["anchor"])
    doms[0] = {o for o in doms[0] if o//4 == anchor}
    nbrs = []
    for i in range(S*S):
        r, c = divmod(i, S)
        out = []
        if c + 1 < S: out.append((i+1, right))
        if c: out.append((i-1, left))
        if r + 1 < S: out.append((i+S, down))
        if r: out.append((i-S, up))
        nbrs.append(out)

    def propagate(doms, queue):
        while queue:
            i = queue.pop()
            if not doms[i]:
                return False
            for j, rel in nbrs[i]:
                allowed = set().union(*(rel[o] for o in doms[i]))
                new = doms[j] & allowed
                if len(doms[i]) == 1:
                    t = next(iter(doms[i]))//4
                    new = {o for o in new if o//4 != t}
                if new != doms[j]:
                    doms[j] = new
                    queue.append(j)
            if len(doms[i]) == 1:
                t = next(iter(doms[i]))//4
                for j in range(S*S):
                    if j != i:
                        new = {o for o in doms[j] if o//4 != t}
                        if new != doms[j]:
                            doms[j] = new
                            queue.append(j)
        return all(doms)

    sols = []
    def search(doms):
        open_ = [i for i in range(S*S) if len(doms[i]) > 1]
        if not open_:
            sols.append([next(iter(d)) for d in doms])
            return
        i = min(open_, key=lambda i: len(doms[i]))
        for o in sorted(doms[i]):
            d = list(doms)
            d[i] = {o}
            if propagate(d, [i]):
                search(d)
            if len(sols) > 1:
                return

    if propagate(doms, list(range(S*S))):
        search(doms)
    assert len(sols) == 1, len(sols)
    return ",".join("%s:%d" % (ids[o//4], o % 4) for o in sols[0])
