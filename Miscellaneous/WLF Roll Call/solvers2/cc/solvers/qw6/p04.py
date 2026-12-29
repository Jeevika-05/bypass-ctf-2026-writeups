import json, itertools, zlib, sys
sys.setrecursionlimit(10000)
d = json.load(open('work/pages/p4.json'))
lex, long_ = d['evidence'][0]['json'], d['evidence'][1]['json']
SYMS = lex['symbols']; ex = [(e['gloss'], e['encoded']) for e in lex['examples']]
dom = {s: None for s in SYMS}
def narrow(s, cand):
    dom[s] = set(cand) if dom[s] is None else dom[s] & set(cand)
for g, e in ex:
    narrow(g[0], {e[:k] for k in (2, 3, 4)})
    narrow(g[2], {e[-k:] for k in (2, 3, 4)})
    mids = {e[i:i + k] for k in (2, 3, 4) for i in range(2, len(e) - 2 - k + 1)}
    narrow(g[1], mids)
print({s: len(v) for s, v in dom.items()})
def splits(g, e, code):
    """yield assignments (dict) of g to e consistent with code; returns list of dicts"""
    out = []
    n = len(e)
    for l1 in (2, 3, 4):
        for l2 in (2, 3, 4):
            l3 = n - l1 - l2
            if l3 not in (2, 3, 4): continue
            parts = (e[:l1], e[l1:l1 + l2], e[l1 + l2:])
            m = {}; ok = True
            for s, p in zip(g, parts):
                c = code.get(s, m.get(s))
                if c is not None and c != p: ok = False; break
                if c is None and p not in dom[s]: ok = False; break
                m[s] = p
            if ok: out.append(m)
    return out
def consistent(code):
    for g, e in ex:
        if not splits(g, e, code): return False
    return True
def prefix_free(code):
    v = list(code.values())
    return not any(a != b and b.startswith(a) for a in v for b in v) and len(set(v)) == len(v)
sols = []
def dfs(code):
    if len(sols) > 3: return
    if len(code) == len(SYMS):
        sols.append(dict(code)); return
    s = min((s for s in SYMS if s not in code), key=lambda s: len(dom[s]))
    for c in sorted(dom[s]):
        code[s] = c
        if prefix_free(code) and consistent(code): dfs(code)
        del code[s]
dfs({})
print('solutions', len(sols))
code = sols[0]
for s in SYMS: print(s, code[s], end='; ')
# decode
enc = long_['encoded']; inv = {v: k for k, v in code.items()}
out = []; i = 0
while i < len(enc):
    for k in (2, 3, 4):
        if enc[i:i + k] in inv: out.append(inv[enc[i:i + k]]); i += k; break
    else: raise SystemExit('decode fail at %d' % i)
msg = ''.join(out)
print('\n', len(msg), long_['symbol_count'], zlib.crc32(msg.encode()) == long_['crc32'])
print(msg)
ans = msg + '|' + ','.join(code[s] for s in SYMS)
open('work/pages/a4.txt', 'w').write(ans); print(ans)
