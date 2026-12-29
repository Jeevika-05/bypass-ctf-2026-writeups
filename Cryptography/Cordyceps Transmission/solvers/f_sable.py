# Sable Grammar: qu-word = subject, za-word = object, other word = verb (stem + tense suffix es/ak/um); word order by tense
import json, sys, collections
d = json.load(open(sys.argv[1]))['observations'][0]['json']; ex, qs = d['examples'], d['queries']
ORDER = {'past': ('O', 'V', 'S'), 'present': ('S', 'O', 'V'), 'future': ('V', 'S', 'O')}
TENSE = {'es': 'future', 'ak': 'past', 'um': 'present'}
NUM = {'il': 'one', 'or': 'many'}
noun = collections.defaultdict(collections.Counter)   # stripped form -> Counter(meaning)
verb = collections.defaultdict(collections.Counter)   # stem -> Counter(meaning)
for e in ex:
    s, sn, v, o, on, t = e['gloss']; ws = e['utterance'].split(); p = dict(zip(ORDER[t], ws))
    assert TENSE[p['V'][-2:]] == t
    for role, m, n in (('S', s, sn), ('O', o, on)):
        f = p[role][2:]
        assert NUM[f[-2:]] == n or n == '?', (f, n)
        if m != '?': noun[f][m] += 1
    if v != '?': verb[p['V'][:-2]][v] += 1
for f, c in noun.items(): assert len(c) == 1, (f, c)
for f, c in verb.items(): assert len(c) == 1, (f, c)
nmap = {f: next(iter(c)) for f, c in noun.items()}; vmap = {f: next(iter(c)) for f, c in verb.items()}
print('noun forms known', len(nmap), 'verb stems known', len(vmap))
# collect all noun forms / verb stems seen anywhere (including unglossed and queries)
allnoun, allverb = set(), set()
def split(u):
    ws = u.split(); vi = [i for i, w in enumerate(ws) if w[:2] not in ('qu', 'za')]
    assert len(vi) == 1, u
    v = ws[vi[0]]; t = TENSE[v[-2:]]; p = dict(zip(ORDER[t], ws)); return p, t
for e in ex:
    p, t = split(e['utterance']); allnoun |= {p['S'][2:], p['O'][2:]}; allverb.add(p['V'][:-2])
unk = []
for q in qs:
    p, t = split(q)
    for f in (p['S'][2:], p['O'][2:]):
        if f not in nmap: unk.append(('noun', f))
    if p['V'][:-2] not in vmap: unk.append(('verb', p['V'][:-2]))
print('unresolved in queries:', unk)
# unglossed-only forms: infer by elimination (meanings never attached to a form of that number)
meanings = sorted({m for m in nmap.values()}); print(len(meanings), 'noun meanings')
byform = collections.defaultdict(set)
for f, m in nmap.items(): byform[(m, NUM[f[-2:]])].add(f)
missing = [(m, n) for m in meanings for n in ('one', 'many') if (m, n) not in byform]
print('missing (meaning,number):', missing)
out = []
for q in qs:
    p, t = split(q)
    s = nmap.get(p['S'][2:]); o = nmap.get(p['O'][2:]); v = vmap.get(p['V'][:-2])
    assert s and o and v, (q, s, o, v)
    out.append('-'.join([s, NUM[p['S'][-2:]], v, o, NUM[p['O'][-2:]], t]))
ans = '|'.join(out); print(ans); open(sys.argv[2], 'w').write(ans)
