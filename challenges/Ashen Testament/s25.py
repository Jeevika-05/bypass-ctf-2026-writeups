"""Stage 25: Causal Order (backtracking by group) and Red Dispatch (branch and bound schedule)."""
import json, itertools, zlib
c = json.load(open('work/s25/r1/chronology.json'))
prec = c['precedence']; groups = sorted(c['groups'], key=lambda g: g['slot_sum']); sols = []
def place(gi, pos, used):
    if gi == len(groups):
        order = ','.join(sorted(pos, key=pos.get))
        if zlib.crc32(order.encode()) == c['order_crc32']: sols.append(order)
        return
    g = groups[gi]; ms = sorted(g['members'])
    for comb in itertools.combinations([i for i in range(24) if i not in used], 4):
        if sum(comb) != g['slot_sum']: continue
        for perm in itertools.permutations(comb):
            if sum(r*p for r, p in enumerate(perm, 1)) != g['weighted']: continue
            new = dict(pos, **dict(zip(ms, perm)))
            if all(new[a] < new[b] for a, b in prec if a in new and b in new):
                place(gi+1, new, used | set(comb))
place(0, {}, set())
print('orders', len(sols)); a1 = sols[0]; print(a1)
s = json.load(open('work/s25/r2/schedule.json'))
print('keys', list(s), str(s['transfer_time'])[:80], str(s['initial_travel'])[:80], str(s['travel_charge'])[:80])
J = s['jobs']; n = len(J); crews = s['crews']
ids = [j['id'] for j in J]
def cell(table, i, k):
    return table[i][k]
it, tc = s['initial_travel'], s['travel_charge']
opts = []
for ci, cr in enumerate(crews):
    lst = []
    for a in range(n):
        for b in range(n):
            fa, fb, tt, tf = s['fees'][ci][a], s['fees'][ci][b], s['transfer_time'][a][b], s['transfer_fee'][a][b]
            if a == b or None in (fa, fb, tt, tf) or it[ci][a] is None: continue
            s1 = max(J[a]['earliest'], cr['ready'] + it[ci][a]); f1 = s1 + J[a]['duration']
            s2 = max(J[b]['earliest'], f1 + tt); f2 = s2 + J[b]['duration']
            if f1 > J[a]['latest_finish'] or f2 > J[b]['latest_finish']: continue
            rig = 0
            for j, st, en in ((a, s1, f1), (b, s2, f2)):
                if J[j]['equipment']:
                    bits = ((1 << (en - st)) - 1) << st
                    rig |= bits
            cost = fa + fb + tf + it[ci][a] * (tc[ci] if isinstance(tc, list) else tc)
            lst.append((cost, (ids[a], ids[b]), 1 << a | 1 << b, rig))
    opts.append(sorted(lst))
best = [10**18, None]
full = (1 << n) - 1
def minrest(k, used, rig):
    tot = 0
    for c_ in range(k, len(crews)):
        m = next((o[0] for o in opts[c_] if not o[2] & used and not o[3] & rig), None)
        if m is None: return None
        tot += m
    return tot
def bb(k, used, rig, cost, ch):
    if k == len(crews):
        if used == full and (cost, ch) < (best[0], best[1] or [('~',)]): best[0], best[1] = cost, ch
        return
    for cst, pair, mask, r in opts[k]:
        if cost + cst > best[0]: break
        if mask & used or r & rig: continue
        low = minrest(k+1, used | mask, rig | r)
        if low is None or cost + cst + low > best[0]: continue
        bb(k+1, used | mask, rig | r, cost + cst, ch + [pair])
bb(0, 0, 0, 0, [])
a2 = '|'.join(f'{crews[i]["id"]}:{p[0]}>{p[1]}' for i, p in enumerate(best[1])) + f'|{best[0]}'
print(a2)
open('work/s25/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
