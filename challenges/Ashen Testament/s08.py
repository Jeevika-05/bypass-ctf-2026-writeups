"""Stage 8: Scarred Inscription (undo indel+substitution, CRC32) and Sequence Alignment (DP)."""
import json, zlib
j = json.load(open('work/s08/r1/inscriptions.json')); al = j['alphabet']; n = j['original_length']
def within2(a, b):
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for k, y in enumerate(b, 1):
            cur.append(min(prev[k] + 1, cur[-1] + 1, prev[k-1] + (x != y)))
        prev = cur
    return prev[-1] <= 2
def solve(rec):
    out = set()
    for c in sorted(rec['copies'], key=len, reverse=True):
        if len(c) == n + 1: bases = [c[:i] + c[i+1:] for i in range(len(c))]
        else: bases = [c[:i] + ch + c[i:] for i in range(len(c) + 1) for ch in al]
        for b in bases:
            for i in range(n):
                for ch in al:
                    s = b[:i] + ch + b[i+1:]
                    if zlib.crc32(s.encode()) == rec['crc32'] and all(within2(s, x) for x in rec['copies']):
                        out.add(s)
        if out: break
    assert len(out) == 1, (rec['index'], out)
    return out.pop()
a1 = ''.join(solve(r) for r in sorted(j['records'], key=lambda r: r['index']))
print(len(j['records']), a1)
a = json.load(open('work/s08/r2/alignment.json'))
x, y, S, D, I = a['first'], a['second'], a['substitution'], a['deletion'], a['insertion']
N, M = len(x), len(y)
T = [[None]*(M+1) for _ in range(N+1)]
for i in range(N, -1, -1):
    for k in range(M, -1, -1):
        opts = []
        if i < N: opts.append((D[x[i]] + T[i+1][k][0], 'D' + T[i+1][k][1]))
        if k < M: opts.append((I[y[k]] + T[i][k+1][0], 'I' + T[i][k+1][1]))
        if i < N and k < M: opts.append((S[x[i]][y[k]] + T[i+1][k+1][0], 'M' + T[i+1][k+1][1]))
        T[i][k] = min(opts) if opts else (0, '')
a2 = f'{T[0][0][0]}|{T[0][0][1]}'
print(a2)
open('work/s08/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
