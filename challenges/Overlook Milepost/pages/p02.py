"""Note 2: the only constant-acceleration track present in every frame."""


def solve(page):
    j = page["evidence"][0]["json"]
    x0, y0 = j["anchored_position"]
    V, A = j["velocity_bounds"], j["acceleration_bounds"]
    frames = [(f["tick"], {tuple(p) for p in f["points"]}) for f in j["frames"]]
    sols = []
    for vx in range(V[0], V[1]+1):
        for ax in range(A[0], A[1]+1):
            xs = [x0 + vx*t + ax*t*(t-1)//2 for t, _ in frames]
            if not all(any(p[0] == x for p in pts) for x, (_, pts) in zip(xs, frames)):
                continue
            for vy in range(V[0], V[1]+1):
                for ay in range(A[0], A[1]+1):
                    path = [(x, y0 + vy*t + ay*t*(t-1)//2) for x, (t, _) in zip(xs, frames)]
                    if all(q in pts for q, (_, pts) in zip(path, frames)):
                        sols.append(((x0, y0, vx, vy, ax, ay), path))
    assert len(sols) == 1, len(sols)
    par, path = sols[0]
    return ",".join(map(str, par)) + "|" + ";".join("%d,%d" % q for q in path)
