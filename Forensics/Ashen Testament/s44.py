"""Stage 44: Factory Interlock (branch and bound) and Ivory Mosaic (nonogram with erased runs and region counts)."""
import json, itertools, sys
q = json.load(open('work/s44/r1/job-shop.json')); J, M = q['jobs'], q['machines']; n = len(J)
def search(limit, k, idx, jr, mr, seq):
    """lexicographically first sequence with makespan <= limit"""
    if len(seq) == 3*n: return list(seq)
    for j in range(n):
        if idx[j] == len(J[j]): continue
        m, d = J[j][idx[j]]; end = max(jr[j], mr[m]) + d
        idx[j] += 1; oj, om = jr[j], mr[m]; jr[j] = mr[m] = end
        lb = max(max(jr[a] + sum(d_ for _, d_ in J[a][idx[a]:]) for a in range(n)),
                 max(mr[x] + sum(d_ for a in range(n) for m_, d_ in J[a][idx[a]:] if m_ == x) for x in range(M)))
        res = None
        if lb <= limit:
            seq.append(j); res = search(limit, k+1, idx, jr, mr, seq); seq.pop()
        idx[j] -= 1; jr[j], mr[m] = oj, om
        if res: return res
    return None
limit = max(sum(d for _, d in j) for j in J)
while True:
    s = search(limit, 0, [0]*n, [0]*n, [0]*M, [])
    if s: break
    limit += 1
a1 = f"{limit}|{','.join(map(str, s))}"; print(a1, flush=True)
g = json.load(open('work/s44/r2/damaged-clues.json')); N = g['size']
def candidates(line):
    runs, total = line['runs'], line['total']
    unk = [i for i, r in enumerate(runs) if r is None]
    rest = total - sum(r for r in runs if r is not None)
    splits = [[]] if not unk else [c for c in itertools.product(range(1, rest+1), repeat=len(unk)) if sum(c) == rest]
    out = set()
    for sp in splits:
        r = list(runs)
        for i, v in zip(unk, sp): r[i] = v
        if sum(r) != total: continue
        k = len(r); free = N - total - (k - 1)
        if free < 0: continue
        for gaps in itertools.combinations(range(free + k), k):
            pos, mask = 0, 0
            for i, (c, run) in enumerate(zip(gaps, r)):
                start = c - i + sum(r[:i]) + i
                mask |= ((1 << run) - 1) << start
            out.add(mask)
    return list(out)
cands = [candidates(l) for l in g['rows']] + [candidates(l) for l in g['columns']]
print('candidates', sum(map(len, cands)), max(map(len, cands)), flush=True)
regions = []
for qi, cnt in enumerate(g['quadrants']):
    h = N//2
    regions.append(([(r, c) for r in range((qi//2)*h, (qi//2)*h+h) for c in range((qi % 2)*h, (qi % 2)*h+h)], cnt))
regions.append(([(i, i) for i in range(N)], g['diagonals'][0])); regions.append(([(i, N-1-i) for i in range(N)], g['diagonals'][1]))
FULL = (1 << N) - 1
def propagate(cands, one, zero):
    while True:
        changed = False
        for li in range(2*N):
            a, o = FULL, 0
            keep = [m for m in cands[li] if m & one[li] == one[li] and not m & zero[li]]
            if not keep: return False
            cands[li] = keep
            for m in keep: a &= m; o |= m
            for bit, arr in ((a, one), (FULL & ~o, zero)):
                new = bit & ~arr[li]
                if new:
                    changed = True; arr[li] |= new
                    for k in range(N):
                        if new >> k & 1:
                            other = N + k if li < N else k
                            pos = li if li < N else li - N
                            arr[other] |= 1 << pos
        for cells, cnt in regions:
            filled = sum(one[r] >> c & 1 for r, c in cells)
            unknown = [(r, c) for r, c in cells if not (one[r] | zero[r]) >> c & 1]
            if filled > cnt or filled + len(unknown) < cnt: return False
            if unknown and (filled == cnt or filled + len(unknown) == cnt):
                arr = zero if filled == cnt else one
                for r, c in unknown: arr[r] |= 1 << c; arr[N+c] |= 1 << r
                changed = True
        if any(one[i] & zero[i] for i in range(2*N)): return False
        if not changed: return True
sols = []
def solve(cands, one, zero):
    if len(sols) > 1 or not propagate(cands, one, zero): return
    unk = [i for i in range(N) if (one[i] | zero[i]) != FULL]
    if not unk:
        sols.append(''.join(str(one[r] >> c & 1) for r in range(N) for c in range(N))); return
    li = min((i for i in range(2*N) if len(cands[i]) > 1), key=lambda i: len(cands[i]))
    r_, k = (li, None) if li < N else (li - N, None)
    bit = next(b for b in range(N) if not (one[li] | zero[li]) >> b & 1)
    r, c = (li, bit) if li < N else (bit, li - N)
    for val in (1, 0):
        o, z = one[:], zero[:]; arr = o if val else z
        arr[r] |= 1 << c; arr[N+c] |= 1 << r
        solve(list(cands), o, z)
solve(cands, [0]*(2*N), [0]*(2*N))
print('solutions', len(sols))
a2 = sols[0]; print(a2[:100])
if len(sols) == 1: open('work/s44/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
