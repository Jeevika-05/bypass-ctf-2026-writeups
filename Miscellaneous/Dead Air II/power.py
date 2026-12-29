#!/usr/bin/env python3
"""Power / 'The five lamps': brute-force which switch (A-F) does which job."""
from itertools import permutations

def step(s, job):                       # s = list of 5 lamps, values mod 7
    if job == 1: return [(x*x + 1) % 7 for x in s]
    if job == 2: return [s[i-1] for i in range(5)]                      # previous lamp
    if job == 3: return [(6-x) % 7 if i % 2 else x for i, x in enumerate(s)]  # sockets 2,4
    if job == 4: return [(6-x) % 7 for x in s]
    if job == 5: return [(s[i] + 2*s[(i+1) % 5]) % 7 for i in range(5)]
    if job == 6: return s[::-1]

def run(strip, switches, jobs):
    s = list(map(int, strip))
    for sw in switches:
        s = step(s, jobs[sw])
    return "".join(map(str, s))

samples = [("60346","BD","46642"), ("30633","FB","21662"), ("60661","EAF","24252")]
targets = [("31256","ADCEBF"), ("32621","CDBAFE"), ("20044","BDFAEC")]

for perm in permutations(range(1, 7)):
    jobs = dict(zip("ABCDEF", perm))
    if all(run(a, sw, jobs) == out for a, sw, out in samples):
        print(jobs, "->", "".join(run(a, sw, jobs) for a, sw in targets))
