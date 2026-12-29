import json, math, itertools
d = json.load(open('work/Obsidian_Lattice.json'))
g = 0
for a, b, c, r in d['bench']:
    g = math.gcd(g, a*b + c - r)
print('gcd', g)
for i, s in enumerate(d['streams']):
    print('stream', i)
    for row in s['calibration']:
        print(row)
    print([t for t, *_ in s['samples']])
