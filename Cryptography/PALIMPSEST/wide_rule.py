import itertools
exec(open('analyze.py').read().split("print('encryption model")[0])
def pool(win, tr, delta, ch):
    q = {'pt': A(ch)}
    q['ct'] = enc(A(ch), win)
    for v in range(10):
        q[f'win{v}'] = win[v]; q[f'new{v}'] = (win[v] + delta[v]) % 26
        q[f'xin{v}'] = tr[v][0]; q[f'xout{v}'] = tr[v][1]
        q[f'xw{v}'] = (tr[v][0] + win[v]) % 26
        q[f'wd{v}'] = W[v][(tr[v][0] + win[v]) % 26]
        q[f'wiI{v}'] = WI[v][tr[v][0]]
        q[f'wiO{v}'] = WI[v][tr[v][1]]
        q[f'xwo{v}'] = (tr[v][1] + win[v]) % 26
    return q
cas = []; seeds = []
for rid, t, ch, win, tr, delta in rows:
    stepped = {w for w in range(10) if delta[w]}
    P = pool(win, tr, delta, ch)
    for w in range(10):
        p = PAR[w]
        lab = delta[w] != 0
        if p >= 0 and p in stepped: cas.append((P, w, p, lab))
        else: seeds.append((P, w, p, lab))
names = list(cas[0][0].keys())
def run(samples, label):
    out = []
    for qn in names:
        for zsel in ('w', 'p', 'root'):
            for sh in range(26):
                for neg in (0, 1):
                    ok = 0
                    for P, w, p, lab in samples:
                        z = {'w': w, 'p': p, 'root': 0}[zsel]
                        if z < 0: z = 0
                        pred = ((P[qn] + sh) % 26) in ENG[z]
                        ok += ((pred != bool(neg)) == lab)
                    out.append((ok, qn, zsel, sh, neg))
    out.sort(reverse=True)
    pos = sum(1 for s in samples if s[3])
    print(label, 'n', len(samples), 'pos', pos, 'baseline', max(pos, len(samples) - pos), out[:6])
run(cas, 'CASCADE')
run(seeds, 'SEEDS(all non-cascade wheels)')
