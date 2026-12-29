"""Drive rule with either child allowed: engaged new window -> parent, else any one unmoved child. Solve all sample words."""
import json, time
from solve import *
from walkrec import words, dist

def moves(win):
    out = {}
    def go(new, moved, seq, w, src):
        for s in (1, -1):
            v = (win[w] + s) % 26
            new[w] = v; mv = moved | {w}; sq = seq + ((w, s, src),)
            p = PAR[w]
            if v in ENG[w]: nxt = [p] if p >= 0 and p not in mv else []
            else:           nxt = [c for c in CH[w] if c not in mv]
            if not nxt: out.setdefault(tuple(new), sq)
            else:
                for t in nxt: go(new, mv, sq, t, w)
            new[w] = win[w]
    base = list(win)
    for seed in range(10): go(base, frozenset(), (), seed, -1)
    return out

def solve_word(start, pt, ct, end, limit=50, budget=150_000):
    L = len(pt); sols = []; n = [0]; memo = {}
    def rec(t, win, path):
        # returns True if this state can reach the word end; memoised on (t, windows)
        key = (t, win)
        if key in memo and memo[key] is False: return False
        n[0] += 1
        if len(sols) >= limit or n[0] > budget: return True
        ok = False; left = L - t - 1
        for new, sq in moves(win).items():
            if any(dist(new[w], end[w]) > left for w in range(10)): continue
            if left == 0:
                sols.append(path + [(list(win), sq)]); ok = True; continue
            if enc_letter(A(pt[t+1]), new)[0] != A(ct[t+1]): continue
            ok |= rec(t+1, new, path + [(list(win), sq)])
        memo[key] = ok
        return ok
    rec(0, tuple(start), [])
    return sols, n[0] <= budget

if __name__ == '__main__':
    msgs = json.load(open(D+'samples.json'))['messages']
    res = {}; t0 = time.time()
    todo = sorted(((f"{m['id']}.{i}", st, pt, ct, end) for m in msgs for i, st, pt, ct, end in words(m)), key=lambda x: len(x[2]))
    for k, st, pt, ct, end in todo:
        if time.time() - t0 > 480: break
        sols, done = solve_word(st, pt, ct, end)
        res[k] = sols; json.dump(res, open('anychild.json', 'w'))
        print(k, len(pt), 'sols', len(sols), '' if done else '(budget)', round(time.time()-t0, 1), flush=True)
