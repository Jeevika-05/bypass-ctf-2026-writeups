"""Stage 24: Sealed Cargo (exact bin packing) and Twofold Inventory (meet in the middle)."""
import json, functools, itertools
c = json.load(open('work/s24/r1/cargo.json')); w, cap = c['weights'], c['capacity']; n = len(w)
inc = {frozenset(p) for p in c['incompatibilities']}
valid = [m for m in range(1, 1 << n) if sum(w[i] for i in range(n) if m >> i & 1) <= cap
         and not any(p <= {i for i in range(n) if m >> i & 1} for p in inc)]
vec = lambda m: [i for i in range(n) if m >> i & 1]
by = {i: sorted((m for m in valid if m & -m == 1 << i), key=vec) for i in range(n)}
@functools.lru_cache(None)
def need(rest):
    if not rest: return 0
    low = (rest & -rest).bit_length() - 1
    return 1 + min((need(rest & ~m) for m in by[low] if m & rest == m), default=99)
rest, bins = (1 << n) - 1, []
while rest:
    low = (rest & -rest).bit_length() - 1
    m = next(m for m in by[low] if m & rest == m and need(rest & ~m) == need(rest) - 1)
    bins.append(vec(m)); rest &= ~m
a1 = f"{len(bins)}|{';'.join(','.join(map(str, b)) for b in bins)}"
print(a1)
q = json.load(open('work/s24/r2/inventory.json')); it = q['items']; cc = tuple(q['class_counts'])
def subsets(part):
    out = [(0, 0, (0,)*5, ())]
    for x in part:
        k = x['class']
        out += [(m + x['mass'], f + x['flux'], cnt[:k] + (cnt[k]+1,) + cnt[k+1:], s + (x['id'],)) for m, f, cnt, s in out if cnt[k] < cc[k]]
    return out
h = len(it) // 2
L = {}
for m, f, cnt, s in subsets(it[:h]): L.setdefault((m, f, cnt), []).append(s)
sols = [sorted(s + s2) for m, f, cnt, s2 in subsets(it[h:]) for s in L.get((q['total_mass'] - m, q['total_flux'] - f, tuple(a - b for a, b in zip(cc, cnt))), [])]
print('solutions', len(sols))
a2 = ','.join(sols[0]); print(a2)
open('work/s24/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
