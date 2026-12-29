# Matching Vault: right[j] = sign_j * left[perm_j] + off_j; fit by consensus over calibration pairs, match records by >=4 of 5 channels
import json, sys, collections
d = {e['name']: e['json'] for e in json.load(open(sys.argv[1]))['observations']}
L, R = d['left-register.json']['records'], d['right-register.json']
cal = R['calibration']; nf = R['calibration_faults']
n = 5; model = []
for j in range(n):
    c = collections.Counter()
    for a, b in cal:
        for i in range(n):
            for s in (1, -1): c[(i, s, b[j] - s * a[i])] += 1
    (i, s, o), cnt = c.most_common(1)[0]
    print(j, c.most_common(2)); assert cnt >= len(cal) - nf
    model.append((i, s, o))
assert sorted(m[0] for m in model) == list(range(n))
pairs = []
for l in L:
    cands = []
    for r in R['records']:
        agree = sum(r['signature'][j] == s * l['signature'][i] + o for j, (i, s, o) in enumerate(model))
        if agree >= n - R['record_faults_per_signature']: cands.append(r['id'])
    assert len(cands) == 1, (l['id'], cands)
    pairs.append((l['id'], cands[0]))
assert len({p[1] for p in pairs}) == len(pairs)
ans = ','.join(f'{a}:{b}' for a, b in sorted(pairs)); print(ans)
open(sys.argv[2], 'w').write(ans)
