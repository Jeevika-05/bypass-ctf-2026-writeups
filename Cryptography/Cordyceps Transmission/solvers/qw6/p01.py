import json, collections
d = json.load(open('work/pages/p1.json'))
ev = {e['name']: e['json'] for e in d['evidence']}
bal, clr, mer = ev['balances.json'], ev['clearing.json'], ev['merchant.json']
def dedupe(lst):
    seen = {}; out = []
    for x in lst:
        k = json.dumps(x, sort_keys=True)
        if x['id'] in seen:
            assert seen[x['id']] == k, ('conflict', x['id'])
            continue
        seen[x['id']] = k; out.append(x)
    return out
pay = dedupe(mer['events']); ref = dedupe(mer['refunds']); cr = dedupe(clr['credits'])
print(len(mer['events']), len(pay), len(mer['refunds']), len(ref), len(clr['credits']), len(cr))
offs = collections.defaultdict(list)
for c in clr['clock_calibration']:
    offs[c['terminal']].append(c['raw'] - c['trusted'])
off = {}
for t, l in offs.items():
    m = collections.Counter(l).most_common(1)[0]
    assert m[1] == 5, (t, l)
    off[t] = m[0]
rates = clr['rates']
def conv(r, a):
    n, dd = rates[r]; return (2 * n * a + dd) // (2 * dd)  # round half up
groups_p = collections.defaultdict(list); groups_c = collections.defaultdict(list)
for p in pay:
    groups_p[(p['terminal'], p['auth'], p['rate'], conv(p['rate'], p['minor']))].append(p)
for c in cr:
    c['t'] = c['raw_time'] - off[c['terminal']]
    groups_c[(c['terminal'], c['auth'], c['rate'], c['settled_minor'])].append(c)
dest = {}
for k, ps in groups_p.items():
    cs = groups_c[k]; assert len(ps) == len(cs), (k, len(ps), len(cs))
    ps.sort(key=lambda p: (p['time'], p['id'])); cs.sort(key=lambda c: (c['t'], c['id']))
    for p, c in zip(ps, cs):
        assert c['t'] - p['time'] in (0, 1), (p, c)
        dest[p['id']] = c['destination']
assert set(groups_c) == set(groups_p)
bypay = {p['id']: p for p in pay}
close = dict(bal['opening'])
for p in pay:
    close[p['source']] -= p['minor']
    close[dest[p['id']]] += conv(p['rate'], p['minor'])
for r in ref:
    p = bypay[r['payment']]
    close[p['source']] += r['minor']
    close[dest[p['id']]] -= conv(p['rate'], r['minor'])
diff = sorted((a, bal['reported_close'][a] - close[a]) for a in close if bal['reported_close'][a] != close[a])
print(len(diff))
ans = ','.join(f'{a}:{v}' for a, v in diff)
print(ans)
open('work/pages/a1.txt', 'w').write(ans)
