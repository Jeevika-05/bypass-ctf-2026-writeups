# Circular Bloom: DFS over k-mer multiset (canonical kmers, mult=round(count/depth)), start at anchor, filter by paired reads
import json, sys, collections
sys.setrecursionlimit(20000)
d = json.load(open(sys.argv[1]))['observations']; ev = {e['name']: e['json'] for e in d}
sr, pr = ev['short-reads.json'], ev['paired-reads.json']
L, k, depth, anchor, reads = sr['length'], sr['k'], sr['nominal_depth'], sr['anchor'], sr['reads']
comp = str.maketrans('ACGT', 'TGCA')
rc = lambda s: s.translate(comp)[::-1]
can = lambda s: min(s, rc(s))
cnt = collections.Counter(can(r) for r in reads)
mult = {c: round(n / depth) for c, n in cnt.items() if round(n / depth) > 0}
tot = sum(mult.values()); print('reads', len(reads), 'distinct canon', len(cnt), 'kept', len(mult), 'total mult', tot, 'L', L)
assert tot == L, (tot, L)
bridges = pr['bridges']
def pair_ok(circ):
    D = circ + circ
    for b in bridges:
        l, r, dist = b['left'], b['right'], b['start_distance']
        ok = False
        for a, c in ((l, r), (rc(r), rc(l))):
            i = -1
            while True:
                i = D.find(a, i + 1, L + 1)
                if i < 0 or i >= L: break
                if D[(i + dist):(i + dist + k)] == c: ok = True; break
            if ok: break
        if not ok: return False
    return True
rem = dict(mult)
assert rem.get(can(anchor), 0) >= 1
rem[can(anchor)] -= 1
seq = list(anchor)
sols = []
def dfs():
    if len(sols) > 50: return
    if len(seq) == L + k - 1:
        s = ''.join(seq)
        if s[L:] == s[:k - 1]:
            circ = s[:L]
            if pair_ok(circ): sols.append(circ)
        return
    suf = ''.join(seq[-(k - 1):])
    for b in 'ACGT':
        c = can(suf + b)
        if rem.get(c, 0) > 0:
            rem[c] -= 1; seq.append(b)
            dfs()
            seq.pop(); rem[c] += 1
dfs()
print('solutions', len(sols))
assert sols
for s in sols[:3]: print(s)
open(sys.argv[2], 'w').write(sols[0])
