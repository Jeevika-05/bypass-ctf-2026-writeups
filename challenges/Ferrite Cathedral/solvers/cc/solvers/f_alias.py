# Alias Notebooks: each alias vector differs from its true base vector in exactly 11 of 30 positions; bijection
import json, sys, hashlib
j = json.load(open(sys.argv[1]))['observations'][0]['json']
locs, als = j['locations'], j['aliases']
out = []
for a, av in als:
    ds = sorted((sum(x != y for x, y in zip(av, lv)), l) for l, lv in locs)
    cand = [l for dd, l in ds if dd == 11]
    print(a, ds[:3], 'cands', cand)
    out.append(cand)
assert all(len(c) == 1 for c in out) and len({c[0] for c in out}) == len(out)
ans = ','.join(c[0] for c in out)
print(ans, hashlib.sha256(ans.encode()).hexdigest() == j['answer_sha256'])
open(sys.argv[2], 'w').write(ans)
