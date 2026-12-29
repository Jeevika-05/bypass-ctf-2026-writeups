"""Words that fail the strict drive rule: allow ONE press to make any tree-path move, to see what the rule is missing."""
import json, itertools, time
from solve import *
from walkrec import words, moves, dist

def tree_path(a, b):
    def up(x):
        r=[x]
        while PAR[x] >= 0: x=PAR[x]; r.append(x)
        return r
    ua, ub = up(a), up(b)
    l = next(x for x in ua if x in ub)
    return ua[:ua.index(l)+1] + ub[:ub.index(l)][::-1]
ANY = [()]
for a in range(10):
    for b in range(a, 10):
        p = tree_path(a, b)
        ANY += [tuple(zip(p, s)) for s in itertools.product((1,-1), repeat=len(p))]

def solve(start, pt, ct, end, limit=6, budget=400_000):
    L=len(pt); sols=[]; n=[0]
    def rec(t, win, path, used):
        n[0]+=1
        if len(sols)>=limit or n[0]>budget: return
        strict = moves(win)
        cands = [(k, None) for k in strict]
        if not used:
            for mv in ANY:
                new=list(win)
                for w,s in mv: new[w]=(new[w]+s)%26
                if tuple(new) not in strict: cands.append((tuple(new), mv))
        left=L-t-1
        for new, mv in cands:
            if any(dist(new[w], end[w]) > left for w in range(10)): continue
            step_ = path + [(list(win), list(new), mv)]
            if left == 0: sols.append(step_); continue
            if enc_letter(A(pt[t+1]), new)[0] != A(ct[t+1]): continue
            rec(t+1, list(new), step_, used or mv is not None)
    rec(0, list(start), [], False)
    return sols, n[0] <= budget

if __name__ == '__main__':
    msgs = json.load(open(D+'samples.json'))['messages']
    solved = {f"{k}" for k, v in json.load(open('walkrec.json')).items() if v}
    out = {}; t0 = time.time()
    for m in msgs:
        for i, st, pt, ct, end in sorted(words(m), key=lambda x: len(x[2])):
            k = f"{m['id']}.{i}"
            if k in solved: continue
            if time.time() - t0 > 450: break
            sols, done = solve(st, pt, ct, end, budget=60_000)
            exc = []
            for p in sols:
                for t, (old, new, mv) in enumerate(p):
                    if mv is not None: exc.append((t, old, mv))
            out[k] = exc; json.dump(out, open('oneoff.json', 'w'))
            eng = lambda old, mv: ' '.join(f"{w}{'+' if s>0 else '-'}{'E' if (old[w]+s)%26 in ENG[w] else '.'}" for w, s in mv) or '(nothing)'
            uniq = sorted({(t, eng(o, mv)) for t, o, mv in exc})
            print(k, len(pt), 'sols', len(sols), '' if done else '(budget)', uniq[:6], round(time.time()-t0), flush=True)
