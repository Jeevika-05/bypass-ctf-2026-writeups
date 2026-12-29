import json, collections
r = json.load(open('work/pages/p44.json'))[1]
ev = {e['name']: e['json'] for e in r['observations']}
ct = ev['compound-traces.json']; rec = ev['recording.json']
print({k: (v if k != 'traces' else len(v)) for k, v in ct.items()})
print({k: (v if k != 'encoded' else len(v)) for k, v in rec.items()})
tr = ct['traces']; print(tr[0]); print(collections.Counter(len(t['inputs']) for t in tr))
S = ct['states']; I = ct['input_symbols']
first = collections.defaultdict(set)
for t in tr: first[(t['start'], t['inputs'][0])].add(t['outputs'][0])
print('first-emission pairs covered', len(first), 'of', len(S) * len(I), 'conflicts', [(k, v) for k, v in first.items() if len(v) > 1])
# per-state output sets known from first emissions
sig = collections.defaultdict(set)
for (s, i), v in first.items(): sig[s] |= v
print({s: sorted(v) for s, v in sorted(sig.items())})
allout = collections.Counter(o for t in tr for o in t['outputs']); print('distinct output bytes', len(allout))
print({k: v for k, v in rec.items() if k not in ('encoded',)})
