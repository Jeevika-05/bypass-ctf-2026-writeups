exec(open('analyze.py').read().split("print('encryption model")[0])
cas = []
for rid, t, ch, win, tr, delta in rows:
    stepped = {w for w in range(10) if delta[w]}
    for p in stepped:
        for pos, c in enumerate(CH[p]):
            cas.append((f'{rid}.{t}', p, c, pos, win, tr, delta, c in stepped))
def test(name, f):
    bad = []
    for rid, p, c, pos, win, tr, delta, lab in cas:
        if f(p, c, win, tr, delta) != lab: bad.append((rid, p, c, pos, lab))
    print(f'{name}: {len(cas) - len(bad)}/{len(cas)} correct; mismatches {bad}')
test('diff(p-c) in E[p]', lambda p, c, win, tr, d: (win[p] - win[c]) % 26 in ENG[p])
test('diff(c-p) in E[p]', lambda p, c, win, tr, d: (win[c] - win[p]) % 26 in ENG[p])
test('diff(p-c) in E[c]', lambda p, c, win, tr, d: (win[p] - win[c]) % 26 in ENG[c])
test('diff(c-p) in E[c]', lambda p, c, win, tr, d: (win[c] - win[p]) % 26 in ENG[c])
test('newp not in E[p]  (first child only)', lambda p, c, win, tr, d: CH[p][0] == c and ((win[p] + d[p]) % 26) not in ENG[p])
test('first: newp∉E[p]  OR  second: diff(p-c)∈E[p]', lambda p, c, win, tr, d: (((win[p] + d[p]) % 26) not in ENG[p]) if CH[p][0] == c else ((win[p] - win[c]) % 26 in ENG[p]))
test('first: newp∉E[p] ; second: (newp-wc)∈E[p]', lambda p, c, win, tr, d: (((win[p] + d[p]) % 26) not in ENG[p]) if CH[p][0] == c else (((win[p] + d[p] - win[c]) % 26) in ENG[p]))
# per-wheel table for the root's children
print('root event details: pwin, wc, diff(p-c), diff in E[0]?, child stepped?')
for rid, p, c, pos, win, tr, delta, lab in cas:
    if p == 0:
        print(rid, 'child', c, 'p', win[p], 'wc', win[c], 'diff', (win[p] - win[c]) % 26, 'in E0', ((win[p] - win[c]) % 26) in ENG[0], 'stepped', lab)
