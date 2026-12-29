"""Stage 32: Numbered Shares (Welch) and Sable Grammar (learn morphemes from the corpus)."""
import json, hashlib, collections, sys
sys.path.append('.')
from gf import welch
o = json.load(open('work/s32/r1/observations.json')); p = o['p']
pos = {((x*x+17*x+9) % p, (x**3+3*x) % p): x for x in range(1, 101)}
pts = [(pos[a, b], v) for a, b, v in o['shares']]
c = welch(pts, 11, 9, p)
a1 = ','.join(map(str, c)); print(a1, hashlib.sha256(a1.encode()).hexdigest() == o['answer_sha256'])
q = json.load(open('work/s32/r2/parallel-corpus.json'))
TENSE = {'es': 'future', 'ak': 'past', 'um': 'present'}; ROLE = {'qu': 'subj', 'za': 'obj'}
forms = collections.defaultdict(collections.Counter); verbs = collections.defaultdict(collections.Counter)
def split(utt):
    nouns, verb = {}, None
    for w in utt.split():
        if w[:2] in ROLE and w[:2] not in nouns: nouns[w[:2]] = w[2:]
        else: verb = w
    return nouns, verb
odd = 0
for ex in q['examples']:
    nouns, verb = split(ex['utterance']); s, sn, v, ob, on, t = ex['gloss']
    if len(nouns) != 2 or verb is None or TENSE.get(verb[-2:]) != t: odd += 1; continue
    if v != '?': verbs[verb[:-2]][v] += 1
    for role, lex, num in (('qu', s, sn), ('za', ob, on)):
        forms[nouns[role]][lex, num] += 1
print('odd', odd, 'forms', len(forms), 'verbs', len(verbs))
amb = {k: c for k, c in forms.items() if len([x for x in c if x[0] != '?']) > 1}
print('ambiguous', list(amb.items())[:5])
NUM = ('il', 'vor')
def noun(f):
    known = [x for x in forms.get(f, {}) if x[0] != '?']
    if known: return known[0]
    for suf, num in (('il', 'one'), ('vor', 'many')):
        if f.endswith(suf):
            stem = f[:-len(suf)]
            lex = {x[0] for s2, n2 in (('il', 'one'), ('vor', 'many')) for x in forms.get(stem + s2, {}) if x[0] != '?'}
            if len(lex) == 1: return (lex.pop(), num)
    return ('?', f)
out = []; missing = []
for u in q['queries']:
    text = u if isinstance(u, str) else u['utterance']
    nouns, verb = split(text); v = verbs.get(verb[:-2])
    s, ob = noun(nouns['qu']), noun(nouns['za'])
    if not v or s[0] == '?' or ob[0] == '?': missing.append((text, s, v, ob))
    else: out.append('-'.join([s[0], s[1], v.most_common(1)[0][0], ob[0], ob[1], TENSE[verb[-2:]]]).lower())
print('missing', len(missing), missing[:8])
a2 = '|'.join(out); print(a2[:300])
open('work/s32/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
