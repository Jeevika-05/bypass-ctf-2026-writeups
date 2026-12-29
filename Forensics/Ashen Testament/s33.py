"""Stage 33: Subset Transcript (meet in the middle) and Two Half-Rounds."""
import json, hashlib
o = json.load(open('work/s33/r1/observations.json')); w = o['weights']; K = 15
def subs(lo, hi):
    out = [(0, 0, 0, 0)]
    for i in range(lo, hi):
        out += [(s + w[i], c + (i+1)**3, n + 1, m | 1 << i) for s, c, n, m in out]
    return out
L = {(s, c, n): m for s, c, n, m in subs(0, 17)}
for s, c, n, m in subs(17, len(w)):
    k = (o['sum'] - s, o['check'] - c, K - n)
    if k in L:
        a1 = ','.join(str(i) for i in range(len(w)) if (L[k] | m) >> i & 1)
        if hashlib.sha256(a1.encode()).hexdigest() == o['answer_sha256']: break
print(a1, hashlib.sha256(a1.encode()).hexdigest() == o['answer_sha256'])
q = json.load(open('work/s33/r2/observations.json'))
for hi_is_L in (True, False):
    sp = lambda b: (b >> 4, b & 15) if hi_is_L else (b & 15, b >> 4)
    F, G = {}, {}; ok = True
    for a, b in q['probes']:
        l, r = sp(a); l2, r2 = sp(b)
        ok &= F.setdefault(r, l ^ l2) == l ^ l2 and G.setdefault(l2, r ^ r2) == r ^ r2
    if not ok: continue
    out = bytearray()
    for b in q['target']:
        l2, r2 = sp(b); r = r2 ^ G[l2]; l = l2 ^ F[r]
        out.append(l << 4 | r if hi_is_L else r << 4 | l)
    a2 = out.rstrip(b'\0').decode('latin1')
    if hashlib.sha256(a2.encode()).hexdigest() == q['answer_sha256']: break
print(a2, hashlib.sha256(a2.encode()).hexdigest() == q['answer_sha256'])
open('work/s33/answers.txt', 'w', newline='\n').write(a1 + '\n' + a2)
