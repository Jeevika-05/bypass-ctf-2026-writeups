#!/usr/bin/env python3
"""Pointer-walker model.  State: windows w[10], pointer q (end of previous walk, initial Q0).
Press with plaintext letter pt:  s=(pt+w[q])%10; walk from s: each visited wheel steps +-1 (free here);
after stepping wheel c (new window nw): if nw in engage[c] -> parent (if exists, unvisited) else an unvisited child (free choice, or stop).
q = last visited wheel.   Prune by ciphertext letter (windows before the press) and word-end windows.
Usage: python3 ptrwalk.py [Q0]   -> per sample message: number of consistent full-message solutions + the learned moves.
"""
import json, sys
D = 'work/pal/'
m = json.load(open(D + 'machine.json'))
E = [set(x) for x in m['engage']]
par = m['linkage']['parent']
ch = {int(k): v for k, v in m['linkage']['children'].items()}
W = m['wiring']; PATH = m['letter_path']
samples = json.load(open(D + 'samples.json'))['messages']


def enc(w, x):
    for k in PATH:
        x = (W[k][(x + w[k]) % 26] - w[k]) % 26
    return x


def walks(w, s):
    """yield (new_windows, last, log, status) for every walk variant from seed s"""
    def rec(w, cur, vis, log):
        for d in (1, -1):
            w2 = list(w); w2[cur] = (w2[cur] + d) % 26
            nw = w2[cur]
            if nw in E[cur]:
                nx = [par[cur]] if par[cur] >= 0 and par[cur] not in vis else []
                kind = 'U'
            else:
                nx = [c for c in ch[cur] if c not in vis]
                kind = 'D'
            lg = log + [(cur, d, kind)]
            yield (w2, cur, lg, 'stop' if nx else 'end')
            for n in nx:
                yield from rec(w2, n, vis | {n}, lg)
    yield from rec(w, s, {s}, [])


def solve_msg(msg, Q0, maxsol=50):
    w0 = msg['start_windows']; pt = [ord(c) - 65 for c in msg['plaintext']]; ct = [ord(c) - 65 for c in msg['ciphertext']]
    ends = []; t = 0
    for L in msg['word_lengths']:
        t += L; ends.append(t)
    wend = {e: msg['word_end_windows'][i] for i, e in enumerate(ends)}
    sols = []
    best = [0]

    def dfs(i, w, q, hist):
        if len(sols) >= maxsol: return
        if i > best[0]: best[0] = i
        if i == len(pt):
            sols.append(hist); return
        if enc(w, pt[i]) != ct[i]: return
        s = (pt[i] + w[q]) % 10
        seen = set()
        for w2, last, lg, st in walks(w, s):
            key = (tuple(w2), last)
            if key in seen: continue
            seen.add(key)
            if (i + 1) in wend and w2 != wend[i + 1]: continue
            dfs(i + 1, w2, last, hist + [(s, lg, st)])
    dfs(0, w0, Q0, [])
    return sols, best[0], len(pt)


if __name__ == '__main__':
    Q0 = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    for msg in samples:
        sols, best, n = solve_msg(msg, Q0)
        print(msg['id'], 'len', n, 'solutions', len(sols), 'deepest press reached', best, flush=True)
        if sols:
            for h in sols[0][:12]: print('   ', h)
