# Red Dispatch: Shared Rig. Each crew gets an ordered pair of jobs; exact B&B with DP lower bound (ignoring rig), rig overlap checked incrementally.
import json, sys
from functools import lru_cache
j = json.load(open(sys.argv[1]))['observations'][0]['json']
jobs, crews = j['jobs'], j['crews']; nj, nc = len(jobs), len(crews)
fees, it, tt, tf, tc = j['fees'], j['initial_travel'], j['transfer_time'], j['transfer_fee'], j['travel_charge']
opts = []   # per crew: list of (a, b, cost, rig_intervals)
for c in range(nc):
    L = []
    for a in range(nj):
        if fees[c][a] is None: continue
        s1 = max(jobs[a]['earliest'], crews[c]['ready'] + it[c][a]); f1 = s1 + jobs[a]['duration']
        if f1 > jobs[a]['latest_finish']: continue
        for b in range(nj):
            if b == a or fees[c][b] is None: continue
            s2 = max(jobs[b]['earliest'], f1 + tt[a][b]); f2 = s2 + jobs[b]['duration']
            if f2 > jobs[b]['latest_finish']: continue
            cost = fees[c][a] + fees[c][b] + tf[a][b] + it[c][a] * tc
            iv = []
            if jobs[a]['equipment']: iv.append((s1, f1))
            if jobs[b]['equipment']: iv.append((s2, f2))
            L.append((a, b, cost, iv))
    opts.append(L)
print('options per crew', [len(o) for o in opts])
FULL = (1 << nj) - 1
@lru_cache(None)
def lb(c, mask):
    if c == nc: return 0 if mask == FULL else 10 ** 9
    best = 10 ** 9
    for a, b, cost, iv in opts[c]:
        m = (1 << a) | (1 << b)
        if mask & m: continue
        best = min(best, cost + lb(c + 1, mask | m))
    return best
best = [10 ** 9, None]
def overlap(iv, taken):
    return any(s < f2 and s2 < f for s, f in iv for s2, f2 in taken)
def dfs(c, mask, cost, taken, vec):
    if cost + lb(c, mask) > best[0]: return
    if c == nc:
        if cost < best[0] or (cost == best[0] and vec < best[1]): best[0] = cost; best[1] = list(vec)
        return
    for a, b, cc, iv in sorted(opts[c], key=lambda o: (o[0], o[1])):
        m = (1 << a) | (1 << b)
        if mask & m or overlap(iv, taken): continue
        dfs(c + 1, mask | m, cost + cc, taken + iv, vec + [(a, b)])
dfs(0, 0, 0, [], [])
print('best', best)
assert best[1]
ans = '|'.join(f"{crews[c]['id']}:{jobs[a]['id']}>{jobs[b]['id']}" for c, (a, b) in enumerate(best[1])) + '|%d' % best[0]
print(ans); open(sys.argv[2], 'w').write(ans)
