# Feedback Cell: S <- a*S + b*input over F_p; fit a,b from probes (s,input,next), invert from terminal state
import json, sys, itertools, hashlib
e = json.load(open(sys.argv[1]))['observations'][0]['json']; p = e['p']; pr = e['probes']
a = b = None
for (s1, i1, n1), (s2, i2, n2) in itertools.combinations(pr, 2):
    det = (s1 * i2 - s2 * i1) % p
    if det == 0: continue
    A = ((n1 * i2 - n2 * i1) * pow(det, -1, p)) % p; B = ((s1 * n2 - s2 * n1) * pow(det, -1, p)) % p
    if sum((A * s + B * i - n) % p == 0 for s, i, n in pr) >= len(pr): a, b = A, B; break
print(a, b, len(pr))
S = e['terminal']
for x in reversed(e['inputs']): S = ((S - b * x) * pow(a, -1, p)) % p
ans = str(S); print(ans, hashlib.sha256(ans.encode()).hexdigest() == e['answer_sha256'])
open(sys.argv[2], 'w').write(ans)
