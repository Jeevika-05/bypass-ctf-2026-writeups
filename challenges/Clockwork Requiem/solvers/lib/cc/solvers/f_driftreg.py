# Drift Register: raw = gain*t + bias + t//period per device; fit by consensus (N-5 agree), invert events by bisection, sort by t
import json, sys, collections
j = json.load(open(sys.argv[1]))['observations'][0]['json']
bad = j['bad_per_device']; lo, hi = j['step_period_bounds']; bl, bh = j['bias_bounds']
cal = collections.defaultdict(list)
for c in j['calibration']: cal[c['device']].append((c['reference'], c['raw']))
par = {}
for dev, pts in sorted(cal.items()):
    sols = []
    for g in j['gain_options']:
        for p in range(lo, hi + 1):
            c = collections.Counter(r - g * t - t // p for t, r in pts)
            b, n = c.most_common(1)[0]
            if n >= len(pts) - bad and bl <= b <= bh: sols.append((g, b, p, n))
    print(dev, len(pts), sols); assert len(sols) == 1
    par[dev] = sols[0][:3]
def inv(dev, raw):
    g, b, p = par[dev]
    lo_, hi_ = 0, 10 ** 7
    while lo_ < hi_:
        mid = (lo_ + hi_) // 2
        if g * mid + b + mid // p < raw: lo_ = mid + 1
        else: hi_ = mid
    assert g * lo_ + b + lo_ // p == raw, (dev, raw)
    return lo_
ev = sorted((inv(e['device'], e['raw']), e['id']) for e in j['events'])
assert len({t for t, _ in ev}) == len(ev)
ans = ','.join(i for _, i in ev) + '|' + ';'.join(f'{d}:{g},{b},{p}' for d, (g, b, p) in sorted(par.items()))
print(ans); open(sys.argv[2], 'w').write(ans)
