# Trajectory Forge: brute force v,a in bounds with anchored x0; genuine track has a detection in every frame
import json, sys, itertools
d = json.load(open(sys.argv[1])); o = d['observations'][0]['json']
x0, y0 = o['anchored_position']; (v0, v1), (a0, a1) = o['velocity_bounds'], o['acceleration_bounds']
frames = [(f['tick'], set(map(tuple, f['points']))) for f in o['frames']]
pos = lambda p0, v, a, t: p0 + v * t + a * t * (t - 1) // 2
sols = []
for vx, vy in itertools.product(range(v0, v1 + 1), repeat=2):
    for ax, ay in itertools.product(range(a0, a1 + 1), repeat=2):
        if all((pos(x0, vx, ax, t), pos(y0, vy, ay, t)) in pts for t, pts in frames):
            sols.append((vx, vy, ax, ay))
print('solutions', sols)
assert len(sols) == 1
vx, vy, ax, ay = sols[0]
ans = f'{x0},{y0},{vx},{vy},{ax},{ay}|' + ';'.join(f'{pos(x0,vx,ax,t)},{pos(y0,vy,ay,t)}' for t, _ in frames)
print(ans); open(sys.argv[2], 'w').write(ans)
