import json
D = 'work/pal/'
M = json.load(open(D + 'machine.json'))
sr = json.load(open(D + 'short_records.json'))['records']
W = M['wiring']; WI = M['wiring_inverse']; PATH = M['letter_path']; ENG = [set(e) for e in M['engage']]
PAR = M['linkage']['parent']; CH = {int(k): v for k, v in M['linkage']['children'].items()}
A = lambda c: ord(c) - 65
def enc(x, win, trace=None):
    for w in PATH:
        xin = x
        x = (W[w][(x + win[w]) % 26] - win[w]) % 26
        if trace is not None: trace[w] = (xin, x)
    return x
rows = []
for r in sr:
    win = list(r['start_windows'])
    for t, ch in enumerate(r['plaintext']):
        tr = {}
        out = enc(A(ch), win, tr)
        assert out == A(r['ciphertext'][t]), (r['id'], t)
        after = r['windows_after_each_press'][t]
        delta = [(b - a) % 26 for a, b in zip(win, after)]
        rows.append((r['id'], t, ch, win[:], tr, delta))
        win = list(after)
print('encryption model verified on', len(rows), 'presses (window used = BEFORE the step)')
for rid, t, ch, win, tr, delta in rows:
    stepped = [w for w in range(10) if delta[w]]
    eng = [w for w in range(10) if win[w] in ENG[w]]
    eng_in = [w for w in range(10) if ((tr[w][0] + win[w]) % 26) in ENG[w]]
    eng_out = [w for w in range(10) if tr[w][1] in ENG[w]]
    eng_xin = [w for w in range(10) if tr[w][0] in ENG[w]]
    print(rid, t, ch, 'stepped', stepped, [d if d <= 13 else d - 26 for d in delta if d], '| win-engaged', eng, '| (x+win) engaged', eng_in, '| xin engaged', eng_xin, '| xout engaged', eng_out)
