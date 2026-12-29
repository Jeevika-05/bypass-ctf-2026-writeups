"""Test the drive rule on samples: per word, depth-first search over (seed wheel, +1/-1 per wheel) with ciphertext pruning."""
import json, sys, time
from solve import *

def moves(win):
    """all (new_windows, seed, ((wheel,sign),...)) allowed by: moved wheel drives parent if engaged else first child."""
    out = {}
    def go(new, moved, seq, w, seed):
        for s in (1, -1):
            v = (win[w] + s) % 26
            n2 = list(new); n2[w] = v
            mv = moved | {w}; sq = seq + ((w, s),)
            if v in ENG[w]:
                nxt = [PAR[w]] if PAR[w] >= 0 and PAR[w] not in mv else [None]
            else:
                ch = CH[w]
                if not ch: nxt = [None]
                elif ch[0] not in mv: nxt = [ch[0]]
                else: nxt = [None] + [c for c in ch[1:] if c not in mv]
            for t in nxt:
                if t is None: out.setdefault(tuple(n2), (seed, sq))
                else: go(n2, mv, sq, t, seed)
    for seed in range(10): go(list(win), frozenset(), (), seed, seed)
    return out

def dist(a, b):
    d = (a - b) % 26
    return min(d, 26 - d)

def solve_word(start, pt, ct, end, limit=200, budget=3_000_000):
    L = len(pt); sols = []; nodes = [0]
    def rec(t, win, path):
        nodes[0] += 1
        if len(sols) >= limit or nodes[0] > budget: return
        for new, info in moves(win).items():
            left = L - t - 1
            if any(dist(new[w], end[w]) > left for w in range(10)): continue
            if left == 0: sols.append(path + [(info, new)]); continue
            if enc_letter(A(pt[t+1]), new)[0] != A(ct[t+1]): continue
            rec(t + 1, list(new), path + [(info, new)])
    rec(0, list(start), [])
    return sols, nodes[0] <= budget

def words(m):
    pos = 0; st = m['start_windows']
    for i, (L, end) in enumerate(zip(m['word_lengths'], m['word_end_windows'])):
        yield i, st, m['plaintext'][pos:pos+L], m['ciphertext'][pos:pos+L], end
        pos += L; st = end

if __name__ == '__main__':
    msgs = json.load(open(D + 'samples.json'))['messages']
    res = {}
    t0 = time.time()
    for m in msgs:
        for i, st, pt, ct, end in words(m):
            assert enc_letter(A(pt[0]), st)[0] == A(ct[0])
            sols, done = solve_word(st, pt, ct, end)
            res[f"{m['id']}.{i}"] = [[[s, list(map(list, sq))] for (s, sq), n in p] for p in sols]
            print(m['id'], i, len(pt), 'solutions', len(sols), '' if done else '(budget hit)', round(time.time()-t0, 1), flush=True)
            json.dump(res, open('walkrec.json', 'w'))
