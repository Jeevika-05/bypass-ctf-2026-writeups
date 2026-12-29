"""Stage 16: Masked Parity Volume and Black Pendulum (run the dynamics backwards)."""
import json, collections, hashlib
o = json.load(open('work/s16/r1/observations.json'))
perm, mask = [], []
for j in range(7):
    (i, m), c = collections.Counter((i, e[j] ^ r[i]) for r, e in o['probes'] for i in range(7)).most_common(1)[0]
    perm.append(i); mask.append(m)
assert sorted(perm) == list(range(7))
data = bytearray()
for row in o['target']:
    r = [None]*7
    for j, v in enumerate(row):
        if v is not None: r[perm[j]] = v ^ mask[j]
    miss = r.index(None); x = 0
    for v in r:
        if v is not None: x ^= v
    r[miss] = x; data += bytes(r[:6])
a1 = data.decode()
print(a1, hashlib.sha256(a1.encode()).hexdigest() == o['answer_sha256'])
s = json.load(open('work/s16/r2/sensor.json'))
imp = s['impulses']; rd = [(r['tick'], r['sensor']) for r in s['readings']]; need = len(rd) - s['corrupt_count']
sols = []
lo, hi = s['divisors'][0], s['divisors'][-1]
for d in range(lo, hi+1):
    for vf in range(s['final_velocity_bounds'][0], s['final_velocity_bounds'][1]+1):
        x, v = s['final_position'], vf; xs = [x]
        for t in range(len(imp)-1, -1, -1):
            x -= v; v = v - imp[t] + x // d; xs.append(x)
        if not (s['initial_x_bounds'][0] <= x <= s['initial_x_bounds'][1] and s['initial_v_bounds'][0] <= v <= s['initial_v_bounds'][1]): continue
        xs.reverse()  # xs[n] = position after n updates
        for k in range(s['clock_shifts'][0], s['clock_shifts'][1]+1):
            for g in s['gain_options']:
                if any(not 0 <= t+k+1 < len(xs) for t, _ in rd): continue
                b, c = collections.Counter(y - g*xs[t+k+1] for t, y in rd).most_common(1)[0]
                if c == need and s['bias_bounds'][0] <= b <= s['bias_bounds'][1]:
                    bad = sorted(t for t, y in rd if y - g*xs[t+k+1] != b)
                    sols.append(f"{x},{v},{d},{vf},{k},{g},{b}|{','.join(map(str, bad))}")
print(sols)
assert len(sols) == 1
open('work/s16/answers.txt', 'w', newline='\n').write(a1 + '\n' + sols[0])
