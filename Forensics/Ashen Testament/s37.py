"""Stage 37: Congruence Matrix (CRT) and Circular Bloom (Eulerian circuits filtered by paired reads)."""
import json, hashlib, random, math, sys, collections
sys.path.append('.')
from gf import solve
o = json.load(open('work/s37/r1/observations.json')); rng = random.Random(10); sol = []
for t in o['tables']:
    p, rows = t['p'], t['rows']
    while True:
        s = solve(rng.sample(rows, 5), p)
        if s and sum(sum(a*b for a, b in zip(r[:5], s)) % p != r[5] % p for r in rows) == 3: break
    sol.append((p, s))
M = math.prod(p for p, _ in sol)
x = [sum(s[i]*(M//p)*pow(M//p, -1, p) for p, s in sol) % M for i in range(5)]
a1 = ','.join(map(str, x)); print(a1, hashlib.sha256(a1.encode()).hexdigest() == o['answer_sha256'])
d = 'work/s37/r2/'
q = json.load(open(d + 'short-reads.json')); br = json.load(open(d + 'paired-reads.json'))['bridges']
k, L, anchor = q['k'], q['length'], q['anchor']
rc = lambda s: s[::-1].translate(str.maketrans('ACGT', 'TGCA'))
cnt = collections.Counter(min(r, rc(r)) for r in q['reads'])
mult = {c: (n + q['nominal_depth']//2)//q['nominal_depth'] for c, n in cnt.items()}
mult = {c: m for c, m in mult.items() if m}
print('total multiplicity', sum(mult.values()), 'expected', L, collections.Counter(mult.values()))
# orient k-mers by walking outward from the anchor
both = {}
for c, m in mult.items(): both.setdefault(c, m); both.setdefault(rc(c), m)
pref = collections.defaultdict(list)
for w in both: pref[w[:-1]].append(w)
seen = {anchor}; stack = [anchor]
while stack:
    w = stack.pop()
    for n in pref[w[1:]]:
        if n not in seen: seen.add(n); stack.append(n)
print('oriented kmers', len(seen), 'canonical', len(mult), 'both strands', sum(1 for w in seen if rc(w) in seen))
out = collections.defaultdict(list)
for w in seen: out[w[:-1]].append(w)
left = {w: both[w] for w in seen}
left[anchor] -= 1
sols = set(); path = [anchor]; steps = 0
def valid(seq):
    occ = collections.defaultdict(set)
    for i in range(L): occ[(seq + seq[:k])[i:i+k]].add(i)
    for b in br:
        for l, r in ((b['left'], b['right']), (rc(b['right']), rc(b['left']))):
            if any((i + b['start_distance']) % L in occ.get(r, ()) for i in occ.get(l, ())): break
        else: return False
    return True
sys.setrecursionlimit(5000)
def dfs(node):
    global steps
    steps += 1
    if steps > 20_000_000: return
    if len(path) == L:
        if node == anchor[:-1]:
            seq = ''.join(w[0] for w in path)
            if valid(seq): sols.add(seq)
        return
    for w in sorted(out[node]):
        if left[w]:
            left[w] -= 1; path.append(w); dfs(w[1:]); path.pop(); left[w] += 1
dfs(anchor[1:])
print('solutions', len(sols), 'steps', steps)
if len(sols) == 1:
    open('work/s37/answers.txt', 'w', newline='\n').write(a1 + '\n' + next(iter(sols)))
