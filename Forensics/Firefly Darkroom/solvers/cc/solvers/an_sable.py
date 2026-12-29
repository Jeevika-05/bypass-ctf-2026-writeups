# exploratory analysis for Sable Grammar (page 36 rec 1)
import json, collections
r = json.load(open('work/pages/p36.json'))[1]
d = r['observations'][0]['json']; ex, qs = d['examples'], d['queries']
print(len(ex), len(qs))
# prefix census
pc = collections.Counter(); sc = collections.Counter()
for e in ex:
    for w in e['utterance'].split(): pc[w[:2]] += 1; sc[w[-2:]] += 1
print('prefix', pc.most_common(8)); print('suffix', sc.most_common(12))
# word order by tense: position of the word without qu/za prefix
for t in ('past', 'present', 'future'):
    c = collections.Counter(); c2 = collections.Counter()
    for e in ex:
        if e['gloss'][5] != t: continue
        ws = e['utterance'].split()
        pat = ''.join('V' if w[:2] not in ('qu', 'za') else w[:2] for w in ws)
        c[pat] += 1
    print(t, c)
# missing glosses
print('unknown glosses', sum('?' in e['gloss'] for e in ex))
print(ex[:3]); print(qs[:5])
