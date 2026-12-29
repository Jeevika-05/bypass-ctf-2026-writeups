exec(open('analyze.py').read().split("print('encryption model")[0])
presses = []
for rid, t, ch, win, tr, delta in rows:
    q = {'pt': A(ch), 'ct': enc(A(ch), win)}
    for v in range(10):
        q[f'win{v}'] = win[v]; q[f'xin{v}'] = tr[v][0]; q[f'xout{v}'] = tr[v][1]
        q[f'xw{v}'] = (tr[v][0] + win[v]) % 26; q[f'wd{v}'] = W[v][(tr[v][0] + win[v]) % 26]
        q[f'xwo{v}'] = (tr[v][1] + win[v]) % 26
    presses.append((q, delta))
names = list(presses[0][0].keys())
n = len(presses)
print('presses', n)
for w in range(10):
    lab = [d[w] != 0 for q, d in presses]
    base = max(sum(lab), n - sum(lab))
    best = []
    for qn in names:
        for z in range(10):                      # which wheel's engage set
            for sh in range(26):
                pred = [((q[qn] + sh) % 26) in ENG[z] for q, d in presses]
                s = sum(p == l for p, l in zip(pred, lab))
                best.append((max(s, n - s), qn, z, sh, 'neg' if n - s > s else 'pos'))
    best.sort(reverse=True)
    print(f'wheel {w}: stepped {sum(lab)}/{n} baseline {base} -> best {best[:3]}')
