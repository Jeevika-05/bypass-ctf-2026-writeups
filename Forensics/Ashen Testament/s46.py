"""Stage 46: Unglossed Register (prefix-free dictionary by constraint search) and Trajectory Forge."""
import json, zlib, itertools
q = json.load(open('work/s46/r1/compound-lexicon.json')); li = json.load(open('work/s46/r1/long-inscription.json'))
ex = [(e['gloss'], e['encoded']) for e in q['examples']]; sym = q['symbols']
lo, hi = q['minimum_lexeme_length'], q['maximum_lexeme_length']
def splits(g, s, dom):
    def rec(i, pos, cur):
        if i == len(g):
            if pos == len(s): yield dict(cur)
            return
        c = g[i]
        for L in range(lo, hi+1):
            w = s[pos:pos+L]
            if len(w) < L: break
            if w in dom[c] and cur.get(c, w) == w:
                fresh = c not in cur; cur[c] = w
                yield from rec(i+1, pos+L, cur)
                if fresh: del cur[c]
    yield from rec(0, 0, {})
allsub = {s[i:i+L] for _, s in ex for L in range(lo, hi+1) for i in range(len(s)-L+1)}
def propagate(dom):
    changed = True
    while changed:
        changed = False
        for g, s in ex:
            sup = {c: set() for c in g}
            for m in splits(g, s, dom):
                for c, w in m.items(): sup[c].add(w)
            for c in sup:
                new = dom[c] & sup[c]
                if new != dom[c]:
                    if not new: return None
                    dom[c] = new; changed = True
        for c in sym:
            if len(dom[c]) == 1:
                w = next(iter(dom[c]))
                for d in sym:
                    if d != c:
                        new = {v for v in dom[d] if not v.startswith(w) and not w.startswith(v)}
                        if new != dom[d]:
                            if not new: return None
                            dom[d] = new; changed = True
    return dom
def search(dom):
    dom = propagate(dom)
    if dom is None: return
    free = [c for c in sym if len(dom[c]) > 1]
    if not free:
        yield {c: next(iter(dom[c])) for c in sym}; return
    c = min(free, key=lambda c: len(dom[c]))
    for w in sorted(dom[c]):
        d = {k: set(v) for k, v in dom.items()}; d[c] = {w}
        yield from search(d)
a1 = None
for m in search({c: set(allsub) for c in sym}):
    inv = {w: c for c, w in m.items()}; s, i, out = li['encoded'], 0, ''
    while i < len(s):
        for L in range(lo, hi+1):
            if s[i:i+L] in inv: out += inv[s[i:i+L]]; i += L; break
        else: break
    if i == len(s) and len(out) == li['symbol_count'] and zlib.crc32(out.encode()) == li['crc32']:
        a1 = out + '|' + ','.join(m[c] for c in sym); break
print(a1)
t = json.load(open('work/s46/r2/tracks.json'))
fr = {f['tick']: {tuple(p) for p in f['points']} for f in t['frames']}; x0, y0 = t['anchored_position']
ticks = sorted(fr); vb, ab = t['velocity_bounds'], t['acceleration_bounds']; hits = []
for vx, vy, ax, ay in itertools.product(range(vb[0], vb[1]+1), range(vb[0], vb[1]+1), range(ab[0], ab[1]+1), range(ab[0], ab[1]+1)):
    for k in ticks:
        if (x0 + vx*k + ax*k*(k-1)//2, y0 + vy*k + ay*k*(k-1)//2) not in fr[k]: break
    else: hits.append((vx, vy, ax, ay))
print(len(ticks), ticks, hits)
assert len(hits) == 1
vx, vy, ax, ay = hits[0]
a2 = f'{x0},{y0},{vx},{vy},{ax},{ay}|' + ';'.join(f'{x0+vx*k+ax*k*(k-1)//2},{y0+vy*k+ay*k*(k-1)//2}' for k in ticks)
print(a2)
open('work/s46/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
