"""Stage 6: Feedback Alphabet (search a, period) and Frozen Recurrence (sampled Gaussian elimination)."""
import json, collections, random, hashlib
o = json.load(open('work/s06/r1/observations.json'))
best = None
for a in range(251):
    for p in range(5, 11):
        cols = [collections.Counter() for _ in range(p)]
        for m, c in o['probes']:
            for i in range(1, len(m)):
                cols[i % p][(c[i] - m[i] - a*c[i-1]) % 251] += 1
        score = sum(x.most_common(1)[0][1] for x in cols)
        if best is None or score > best[0]: best = (score, a, p, [x.most_common(1)[0][0] for x in cols])
score, a, p, k = best
print('a', a, 'period', p, 'score', score, sum(len(m) - 1 for m, c in o['probes']))
first = collections.Counter((c[0] - m[0]) % 251 for m, c in o['probes']).most_common(1)[0][0]
t = o['target']
msg = [(t[0] - first) % 251] + [(t[i] - k[i % p] - a*t[i-1]) % 251 for i in range(1, len(t))]
a1 = bytes(msg).decode('latin1')
print(repr(a1), hashlib.sha256(a1.encode()).hexdigest() == o.get('answer_sha256'))

r = json.load(open('work/s06/r2/recurrence.json')); P, n = r['modulus'], r['order']
def solve(rows):
    M = [row[:] for row in rows]
    for c in range(n):
        piv = next((i for i in range(c, len(M)) if M[i][c]), None)
        if piv is None: return None
        M[c], M[piv] = M[piv], M[c]
        inv = pow(M[c][c], -1, P); M[c] = [v*inv % P for v in M[c]]
        for i in range(len(M)):
            if i != c and M[i][c]:
                f = M[i][c]; M[i] = [(x - f*y) % P for x, y in zip(M[i], M[c])]
    return [M[i][n] for i in range(n)]
def step(seq, co): return sum(c*seq[-1-i] for i, c in enumerate(co)) % P
eqs = [[tr[10-i] for i in range(n)] + [tr[11]] for tr in r['traces']]
rng = random.Random(1)
for trial in range(2000):
    co = solve(rng.sample(eqs, n))
    if co and sum(step(tr[:11], co) == tr[11] for tr in r['traces']) > 40: break
errs = collections.Counter()
for tr in r['traces']:
    s = tr[:11]
    for _ in range(len(tr) - 11): s.append(step(s, co))
    errs[sum(x != y for x, y in zip(s, tr))] += 1
print('trial', trial, 'altered-per-trace', errs)
s = list(r['terminal_seed'])
for _ in range(r['forecast_count']): s.append(step(s, co))
a2 = ','.join(map(str, co)) + '|' + ','.join(map(str, s[n:]))
print(a2)
open('work/s06/answers.txt', 'w', newline='\n', encoding='utf-8').write(a1 + '\n' + a2)
