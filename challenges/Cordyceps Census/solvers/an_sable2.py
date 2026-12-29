import json, collections
r = json.load(open('work/pages/p36.json'))[1]
d = r['observations'][0]['json']; ex, qs = d['examples'], d['queries']
ORDER = {'past': ('O', 'V', 'S'), 'present': ('S', 'O', 'V'), 'future': ('V', 'S', 'O')}
def parse(u, tense):
    ws = u.split(); return {role: w for role, w in zip(ORDER[tense], ws)}
forms = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))  # role -> strippedform -> Counter((meaning, num))
verbs = collections.defaultdict(collections.Counter)
for e in ex:
    s, sn, v, o, on, t = e['gloss']; p = parse(e['utterance'], t)
    forms['S'][p['S'][2:]][(s, sn)] += 1; forms['O'][p['O'][2:]][(o, on)] += 1
    verbs[p['V']][(v, t)] += 1
for role in 'SO':
    amb = {k: v for k, v in forms[role].items() if len(v) > 1}
    print(role, 'forms', len(forms[role]), 'ambiguous', len(amb), list(amb.items())[:3])
# cross-role consistency: same stripped form, different roles
both = set(forms['S']) & set(forms['O']); print('forms in both roles', len(both))
bad = [(f, dict(forms['S'][f]), dict(forms['O'][f])) for f in both if set(forms['S'][f]) != set(forms['O'][f])]
print('inconsistent', len(bad), bad[:3])
print('verbs', len(verbs), sum(len(v) > 1 for v in verbs.values()))
# meaning -> forms
mf = collections.defaultdict(set)
for role in 'SO':
    for f, c in forms[role].items():
        for (m, n) in c:
            if m != '?': mf[(m, n)].add(f)
print(len(mf)); print(sorted(mf.items())[:12])
# query forms coverage
known = set(forms['S']) | set(forms['O'])
miss = 0
for q in qs:
    for t in ORDER:
        pass
print('queries sample', qs[:3])
