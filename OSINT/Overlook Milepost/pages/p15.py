"""Note 15: anchored polyomino exact cover."""


def solve(page):
    j = page["evidence"][0]["json"]
    W, H = j["width"], j["height"]
    holes = {tuple(c) for c in j["holes"]}
    board = {(x, y) for x in range(W) for y in range(H)} - holes
    anchors = j["anchors"]
    if isinstance(anchors, list):
        anchors = {a[0]: a[1:] if len(a) > 2 else a[1] for a in anchors}
    reserved = {tuple(v): k for k, v in anchors.items()}
    places = {}
    for pid, cells in j["pieces"].items():
        found = set()
        for flip in (1, -1):
            shape = [(flip*x, y) for x, y in cells]
            for _ in range(4):
                shape = [(-y, x) for x, y in shape]
                for dx in range(-8, 17):
                    for dy in range(-8, 17):
                        s = frozenset((x+dx, y+dy) for x, y in shape)
                        if s <= board and all(reserved[c] == pid for c in s if c in reserved) \
                                and (pid not in anchors or tuple(anchors[pid]) in s):
                            found.add(s)
        places[pid] = sorted(found, key=sorted)
    sols = []

    def rec(free, left, chosen):
        if len(sols) > 1:
            return
        if not left:
            if not free:
                sols.append(dict(chosen))
            return
        options = {c: [] for c in free}
        for pid in left:
            n = 0
            for s in places[pid]:
                if s <= free:
                    n += 1
                    for c in s:
                        options[c].append((pid, s))
            if not n:
                return
        choice = min(options.values(), key=len) if free else []
        for pid, s in choice:
            chosen[pid] = s
            rec(free - s, left - {pid}, chosen)
            del chosen[pid]

    rec(frozenset(board), frozenset(places), {})
    assert len(sols) == 1, len(sols)
    return "|".join("%s:%s" % (pid, ",".join("%d.%d" % (x, y) for x, y in sorted(s, key=lambda c: (c[1], c[0]))))
                    for pid, s in sorted(sols[0].items()))
