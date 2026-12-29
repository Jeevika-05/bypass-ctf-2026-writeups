def solve(data):
    d = data if 'base' in data else data['observations.json']
    base = d['base']  # [label, x, y]
    unl = d['unlabelled']  # [x,y]
    unl_set = set(tuple(p) for p in unl)

    best = None
    for axis_ex in (False, True):
        for sx in range(2, 7):
            for sy in range(2, 7):
                # try each base point against each unlabelled point to get offset candidate
                seen_offsets = set()
                for label, bx, by in base:
                    px, py = (by, bx) if axis_ex else (bx, by)
                    for ux, uy in unl:
                        ox = ux - sx * px
                        oy = uy - sy * py
                        if (ox, oy) in seen_offsets:
                            continue
                        seen_offsets.add((ox, oy))
                        matches = []
                        for label2, bx2, by2 in base:
                            px2, py2 = (by2, bx2) if axis_ex else (bx2, by2)
                            tp = (sx * px2 + ox, sy * py2 + oy)
                            if tp in unl_set:
                                matches.append(label2)
                        if best is None or len(matches) > len(best[0]):
                            best = (matches, axis_ex, sx, sy, ox, oy)
    matches, axis_ex, sx, sy, ox, oy = best
    return ",".join(sorted(matches))
