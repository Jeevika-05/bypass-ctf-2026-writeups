"""Stage 12: Postfix Scriptorium (6! mappings) and Coupled Placement (branch and bound)."""
import json, itertools, zlib
d = json.load(open('work/s12/r1/experiments.json'))
F = {'ADD': lambda a, b: (a+b) & 255, 'SUB': lambda a, b: (a-b) & 255, 'MUL': lambda a, b: (a*b) & 255, 'XOR': lambda a, b: a ^ b,
     'ROL': lambda a, b: ((a << (b % 8)) | (a >> (8 - b % 8))) & 255, 'MIX': lambda a, b: (3*a+5*b) & 255}
def run(e, m):
    st = []
    for t in e:
        if isinstance(t, int): st.append(t)
        else:
            b, a = st.pop(), st.pop(); st.append(F[m[t]](a, b))
    assert len(st) == 1
    return st[0]
tags = d['operators']
maps = [dict(zip(tags, x)) for x in itertools.permutations(F)]
good = [m for m in maps if sum(run(c['expression'], m) == c['result'] for c in d['calibration']) >= len(d['calibration']) - d['faults']]
print('mappings', len(good))
msg = bytes(run(e, good[0]) for e in d['program'])
assert zlib.crc32(msg) == d['crc32']
a1 = msg.decode() + '|' + ','.join(f'{t}:{good[0][t]}' for t in sorted(tags))
print(a1)
q = json.load(open('work/s12/r2/placement.json'))
P, D, W = q['placement'], q['distance'], q['interaction']; n = len(P)
best = [10**18, []]
order = sorted(range(n), key=lambda i: -sum(W[i]))
def bb(k, asg, used, cost):
    if k == n:
        if cost < best[0]: best[0], best[1] = cost, [dict(asg)]
        elif cost == best[0]: best[1].append(dict(asg))
        return
    lb = 0
    for i in order[k:]:
        c = [P[i][s] + sum(W[i][j]*D[s][t] for j, t in asg.items()) for s in range(n) if s not in used and P[i][s] is not None]
        if not c: return
        lb += min(c)
    if cost + lb > best[0]: return
    i = order[k]
    cand = sorted((P[i][s] + sum(W[i][j]*D[s][t] for j, t in asg.items()), s) for s in range(n) if s not in used and P[i][s] is not None)
    for c, s in cand:
        asg[i] = s; used.add(s); bb(k+1, asg, used, cost + c); used.discard(s); del asg[i]
bb(0, {}, set(), 0)
print('optima', len(best[1]))
a2 = ','.join(str(best[1][0][i]) for i in range(n)) + f'|{best[0]}'
print(a2)
open('work/s12/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
