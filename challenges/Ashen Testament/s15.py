"""Stage 15: Interaction Ghost (robust regression) and Copper Ledger (reconciliation)."""
import json, itertools, random, collections
from fractions import Fraction
q = json.load(open('work/s15/r1/samples.json')); rows = q['rows']; B = q['bound']; need = len(rows) - q['corrupt_rows']
def solve(M):
    M = [[Fraction(v) for v in r] for r in M]; n = len(M)
    for c in range(n):
        piv = next((i for i in range(c, n) if M[i][c]), None)
        if piv is None: return None
        M[c], M[piv] = M[piv], M[c]; M[c] = [v / M[c][c] for v in M[c]]
        for i in range(n):
            if i != c and M[i][c]:
                f = M[i][c]; M[i] = [a - f*b for a, b in zip(M[i], M[c])]
    return [r[n] for r in M]
rng = random.Random(3); found = None
for it in range(3000):
    for i, k in itertools.combinations(range(q['features']), 2):
        vec = lambda r: [1] + r['features'] + [r['features'][i]*r['features'][k]]
        s = solve([vec(r) + [r['output']] for r in rng.sample(rows, 8)])
        if not s or any(v.denominator != 1 or abs(v) > B for v in s): continue
        s = [int(v) for v in s]
        bad = [r['id'] for r in rows if sum(a*b for a, b in zip(vec(r), s)) != r['output']]
        if len(bad) == q['corrupt_rows']: found = (i, k, s, sorted(bad)); break
    if found: break
i, k, s, bad = found
a1 = f"{i},{k}|{','.join(map(str, s))}|{','.join(bad)}"
print(a1)
d = 'work/s15/r2/'
bal = json.load(open(d + 'balances.json')); cl = json.load(open(d + 'clearing.json')); mr = json.load(open(d + 'merchant.json'))
def dedup(x):
    seen = {}
    for e in x:
        assert seen.setdefault(e['id'], e) == e, 'conflicting duplicate'
    return list(seen.values())
events, credits, refunds = dedup(mr['events']), dedup(cl['credits']), dedup(mr['refunds'])
off = collections.defaultdict(collections.Counter)
for c in cl['clock_calibration']: off[c['terminal']][c['raw'] - c['trusted']] += 1
off = {t: c.most_common(1)[0][0] for t, c in off.items()}
rates = dict(cl['rates']) if isinstance(cl['rates'], list) else cl['rates']
conv = lambda rate, a: (2*rates[rate][0]*a + rates[rate][1]) // (2*rates[rate][1])
gp, gc = collections.defaultdict(list), collections.defaultdict(list)
for e in events: gp[e['terminal'], e['auth'], e['rate'], conv(e['rate'], e['minor'])].append((e['time'], e['id'], e))
for c in credits: gc[c['terminal'], c['auth'], c['rate'], c['settled_minor']].append((c['raw_time'] - off[c['terminal']], c['id'], c))
assert set(gp) == set(gc)
match = {}
for key in gp:
    a, b = sorted(gp[key], key=lambda t: t[:2]), sorted(gc[key], key=lambda t: t[:2])
    assert len(a) == len(b)
    for (t, pid, e), (ct, cid, c) in zip(a, b):
        assert ct - t in (0, 1), (key, t, ct)
        match[pid] = (e, c)
close = collections.Counter(dict(bal['opening']))
for pid, (e, c) in match.items():
    close[e['source']] -= e['minor']; close[c['destination']] += c['settled_minor']
for r in refunds:
    e, c = match[r['payment']]
    close[e['source']] += r['minor']; close[c['destination']] -= conv(e['rate'], r['minor'])
rep = dict(bal['reported_close'])
diff = {a: rep[a] - close[a] for a in rep if rep[a] != close[a]}
print('payments', len(events), 'refunds', len(refunds), 'mismatches', len(diff))
assert len(diff) == 11
a2 = ','.join(f'{a}:{diff[a]}' for a in sorted(diff))
print(a2)
open('work/s15/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
