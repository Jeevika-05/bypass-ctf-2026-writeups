"""Recover per-keypress windows inside every word of samples.json by meet-in-the-middle.
Prior: each press changes the windows of a set of wheels forming a simple PATH in the tree, each by +1 or -1 (at most MAXNEG negatives)."""
import json, itertools, sys, time
import numpy as np
D = 'work/pal/'
M = json.load(open(D + 'machine.json'))
W = np.array(M['wiring']); PATH = M['letter_path']
PAR = M['linkage']['parent']
MAXNEG = int(sys.argv[1]) if len(sys.argv) > 1 else 1
def nbrs(w): return ([PAR[w]] if PAR[w] >= 0 else []) + M['linkage']['children'][str(w)]
def tree_path(u, v):
    prev = {u: None}; q = [u]
    while q:
        x = q.pop(0)
        for n in nbrs(x):
            if n not in prev: prev[n] = x; q.append(n)
    p = [v]
    while prev[p[-1]] is not None: p.append(prev[p[-1]])
    return p
paths = {frozenset(tree_path(u, v)) for u in range(10) for v in range(u, 10)}
opts = []
for P in paths:
    P = sorted(P)
    for signs in itertools.product((1, -1), repeat=len(P)):
        if sum(1 for s in signs if s < 0) <= MAXNEG:
            d = [0] * 10
            for w, s in zip(P, signs): d[w] = s
            opts.append(d)
OPTS = np.array(opts, dtype=np.int8)
print('paths', len(paths), 'options per press', len(OPTS), '(MAXNEG', MAXNEG, ')', flush=True)
POW = (26 ** np.arange(10)).astype(np.int64)
def enc_all(S, pt):
    x = np.full(len(S), pt, dtype=np.int64)
    S64 = S.astype(np.int64)
    for w in PATH:
        x = (W[w][(x + S64[:, w]) % 26] - S64[:, w]) % 26
    return x
def key(S): return (S.astype(np.int64) * POW).sum(1)
def solve_word(w0, E, pts, cts):
    L = len(pts); h = L // 2; K = L - h
    # forward
    fw = []   # passed arrays per level: (S, par, opt)
    S = np.array([w0], dtype=np.int8); par = np.array([-1]); opt = np.array([-1])
    levels = [(S, par, opt)]
    for t in range(1, h + 1):
        S, _, _ = levels[-1]
        mask = enc_all(S, pts[t - 1]) == cts[t - 1]
        idx = np.nonzero(mask)[0]
        if len(idx) == 0: return []
        Sp = S[idx]
        levels[-1] = (Sp, levels[-1][1][idx], levels[-1][2][idx])
        cand = ((Sp[:, None, :].astype(np.int16) + OPTS[None, :, :]) % 26).astype(np.int8)
        n, o = len(Sp), len(OPTS)
        par = np.repeat(np.arange(n), o); opt = np.tile(np.arange(o), n)
        levels.append((cand.reshape(-1, 10), par, opt))
    Fh = levels[-1]
    # backward
    back = [(np.array([E], dtype=np.int8), np.array([-1]), np.array([-1]))]
    for k in range(1, K + 1):
        Sprev = back[-1][0]
        cand = ((Sprev[:, None, :].astype(np.int16) - OPTS[None, :, :]) % 26).astype(np.int8).reshape(-1, 10)
        par = np.repeat(np.arange(len(Sprev)), len(OPTS)); opt = np.tile(np.arange(len(OPTS)), len(Sprev))
        press = L - k + 1               # 1-based press whose check uses w_{L-k}
        mask = enc_all(cand, pts[press - 1]) == cts[press - 1]
        idx = np.nonzero(mask)[0]
        back.append((cand[idx], par[idx], opt[idx]))
        if len(idx) == 0: return []
    Bk = back[K]
    kf = key(Fh[0]); kb = key(Bk[0])
    order = np.argsort(kb); kb_s = kb[order]
    lo = np.searchsorted(kb_s, kf, 'left'); hi = np.searchsorted(kb_s, kf, 'right')
    sols = []
    for fi in np.nonzero(hi > lo)[0]:
        for bi in order[lo[fi]:hi[fi]]:
            # forward chain
            deltas = [None] * L; wins = [None] * (L + 1)
            i = fi
            for t in range(h, 0, -1):
                S, par, opt = levels[t]
                deltas[t - 1] = opts[opt[i]]; wins[t] = S[i].tolist(); i = par[i]
            wins[0] = w0
            # backward chain
            j = bi; kk = K
            wins[h] = Bk[0][bi].tolist()
            while kk > 0:
                S, par, opt = back[kk]
                press = L - kk + 1          # delta index = press-1 for step from w_{L-kk} to w_{L-kk+1}
                deltas[press - 1] = opts[opt[j]]
                j = par[j]; kk -= 1
                wins[L - kk] = back[kk][0][j].tolist()
            sols.append((wins, deltas))
    return sols
if __name__ == '__main__':
    samples = json.load(open(D + 'samples.json'))['messages']
    out = []
    t0 = time.time()
    for m in samples:
        pos = 0; prev = m['start_windows']
        for wl, we in zip(m['word_lengths'], m['word_end_windows']):
            pts = [ord(c) - 65 for c in m['plaintext'][pos:pos + wl]]; cts = [ord(c) - 65 for c in m['ciphertext'][pos:pos + wl]]
            sols = solve_word(prev, we, pts, cts)
            print(m['id'], 'word at', pos, 'len', wl, '->', len(sols), 'solutions', round(time.time() - t0), 's', flush=True)
            out.append(dict(id=m['id'], pos=pos, len=wl, pts=pts, cts=cts, start=prev, end=we, sols=[dict(wins=s[0], deltas=s[1]) for s in sols[:5]], nsols=len(sols)))
            pos += wl; prev = we
            json.dump(out, open('recon_MAXNEG%d.json' % MAXNEG, 'w'))
    print('done')
