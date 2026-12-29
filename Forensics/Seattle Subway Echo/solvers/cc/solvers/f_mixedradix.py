# Mixed Radix: find export permutation (position j holds digit i) consistent with probes, decode target
import json, sys, hashlib
j = json.load(open(sys.argv[1]))['observations'][0]['json']
bases, probes, target = j['bases'], j['probes'], j['target']
n = len(bases)
def digits(N):
    out = []
    for b in bases: out.append(N % b); N //= b
    return out
dig = [digits(N) for N, _ in probes]
src = []
for pos in range(n):
    c = [i for i in range(n) if sum(dig[p][i] == probes[p][1][pos] for p in range(len(probes))) >= len(probes) - 0]
    print(pos, c); src.append(c)
assert all(len(c) == 1 for c in src)
perm = [c[0] for c in src]; assert sorted(perm) == list(range(n))
d = [0] * n
for pos, i in enumerate(perm): d[i] = target[pos]
N = 0; m = 1
for i in range(n): N += d[i] * m; m *= bases[i]
ans = str(N); print(ans, hashlib.sha256(ans.encode()).hexdigest() == j['answer_sha256'])
open(sys.argv[2], 'w').write(ans)
