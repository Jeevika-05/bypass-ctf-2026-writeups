"""Open up one corner case of the drive rule at a time and count how many sample words become solvable."""
import json, sys, time
import walkrec
from walkrec import *

FLAGS = set()
def moves(win):
    out = {}
    def go(new, moved, seq, w, seed):
        for s in (1, -1):
            v = (win[w] + s) % 26
            n2 = list(new); n2[w] = v
            mv = moved | {w}; sq = seq + ((w, s),)
            p, ch = PAR[w], CH[w]
            nb = [x for x in ([p] if p >= 0 else []) + ch if x not in mv]
            if v in ENG[w]:
                if p >= 0 and p not in mv: nxt = [p]
                elif p < 0:  nxt = [None] + (nb if 'rootE' in FLAGS else [])      # root has no parent
                else:        nxt = [None] + (nb if 'backE' in FLAGS else [])      # parent is the sender
            else:
                if not ch:   nxt = [None] + (nb if 'leaf' in FLAGS else [])       # leaf, nothing below
                elif ch[0] not in mv: nxt = [ch[0]]
                else:        nxt = [None] + (nb if 'back' in FLAGS else [])       # first child is the sender
            for t in nxt:
                if t is None: out.setdefault(tuple(n2), (seed, sq))
                else: go(n2, mv, sq, t, seed)
    for seed in range(10): go(list(win), frozenset(), (), seed, seed)
    return out

if __name__ == '__main__':
    msgs = json.load(open(D + 'samples.json'))['messages']
    for flags in [set(), {'back'}, {'rootE'}, {'backE'}, {'leaf'}, {'back','rootE','backE','leaf'}]:
        FLAGS.clear(); FLAGS.update(flags); walkrec.moves = moves
        solved = []; hit = 0; t0 = time.time()
        for m in msgs:
            for i, st, pt, ct, end in words(m):
                sols, done = solve_word(st, pt, ct, end, limit=20, budget=200_000)
                hit += not done
                if sols: solved.append(f"{m['id']}.{i}:{len(sols)}")
        print(sorted(flags), 'solved', len(solved), 'budget-hit', hit, solved, round(time.time()-t0,1), flush=True)
