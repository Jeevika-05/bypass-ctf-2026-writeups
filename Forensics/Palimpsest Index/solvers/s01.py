"""Solvers for record 1 puzzle types."""
import itertools
import json


def trajectory_forge(header, files):
    d = json.loads(files["tracks.json"])
    frames = [(f["tick"], {tuple(p) for p in f["points"]}) for f in d["frames"]]
    x0, y0 = d["anchored_position"]
    vl, vh = d["velocity_bounds"]
    al, ah = d["acceleration_bounds"]
    motions = list(itertools.product(range(vl, vh + 1), range(al, ah + 1)))

    def pos(p0, v, a, t):
        return p0 + v * t + a * t * (t - 1) // 2

    xsets = [{p[0] for p in pts} for _, pts in frames]
    ysets = [{p[1] for p in pts} for _, pts in frames]
    xs = [(v, a) for v, a in motions if all(pos(x0, v, a, t) in s for (t, _), s in zip(frames, xsets))]
    ys = [(v, a) for v, a in motions if all(pos(y0, v, a, t) in s for (t, _), s in zip(frames, ysets))]
    found = []
    for (vx, ax), (vy, ay) in itertools.product(xs, ys):
        track = [(pos(x0, vx, ax, t), pos(y0, vy, ay, t)) for t, _ in frames]
        if all(p in pts for p, (_, pts) in zip(track, frames)):
            found.append(((x0, y0, vx, vy, ax, ay), track))
    assert len(found) == 1, found
    params, track = found[0]
    return ",".join(map(str, params)) + "|" + ";".join("%d,%d" % p for p in track)


def column_cipher(header, files):
    d = json.loads(files["observations.json"])
    found = set()
    for perm in itertools.permutations(range(7)):
        fwd, back = {}, {}
        ok = True
        for plain, cipher in d["probes"]:
            for block in range(0, len(plain), 7):
                for i in range(7):
                    p, c = plain[block + perm[i]], cipher[block + i]
                    if fwd.setdefault(p, c) != c or back.setdefault(c, p) != p:
                        ok = False
                        break
                if not ok:
                    break
            if not ok:
                break
        if ok:
            t = d["target"]
            out = [""] * len(t)
            for block in range(0, len(t), 7):
                for i in range(7):
                    out[block + perm[i]] = back[t[block + i]]
            found.add("".join(out)[: d["length"]])
    assert len(found) == 1, found
    return found.pop()


SOLVERS = {"Trajectory Forge": trajectory_forge, "Column Cipher": column_cipher}
