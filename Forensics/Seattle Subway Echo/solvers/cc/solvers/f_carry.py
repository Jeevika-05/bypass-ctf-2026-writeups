# Carry Cipher: y=a*x+b+S, S<-3S+5x+y over F_p, unknown a,b,S0 (nonzero a,b); fit from probes (x_list,y_list), invert target
import json, sys, hashlib
j = json.load(open(sys.argv[1]))['observations'][0]['json']; p = j['p']; probes = j['probes']
def enc(xs, a, b, S):
    ys = []
    for x in xs:
        y = (a * x + b + S) % p; ys.append(y); S = (3 * S + 5 * x + y) % p
    return ys
sols = []
x0, y0 = probes[0][0][0], probes[0][1][0]
for a in range(1, p):
    for b in range(1, p):
        S0 = (y0 - a * x0 - b) % p
        if all(enc(xs, a, b, S0) == ys for xs, ys in probes): sols.append((a, b, S0))
print('solutions', sols); assert len(sols) == 1
a, b, S = sols[0]; ainv = pow(a, -1, p); out = []
for y in j['target']:
    x = ((y - b - S) * ainv) % p; out.append(x); S = (3 * S + 5 * x + y) % p
ans = bytes(out).decode(); print(ans, hashlib.sha256(ans.encode()).hexdigest() == j['answer_sha256'])
open(sys.argv[2], 'w').write(ans)
