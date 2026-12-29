import random
exec(open('recon4.py').read().replace("forms = {", "forms = {}\nunused = {").split("for i, s in enumerate")[0])
forms = {
 'affine tag~x':  lambda x,t: [1, x, t],
 'mobius tag~x':  lambda x,t: [1, x, t, x*t],
 'quad tag(x)':   lambda x,t: [1, x, x*x, t],
 'quad x(tag)':   lambda x,t: [1, t, t*t, x],
 'cube tag(x)':   lambda x,t: [1, x, x*x, x*x*x, t],
 'quad mobius':   lambda x,t: [1, x, x*x, t, t*x, t*x*x],
}
for i, s in enumerate(d['streams']):
    for name, f in forms.items():
        F = [[v % p for v in f(r[0], r[1])] for r in s['calibration']]
        k = len(F[0]) - 1
        best = (0, None)
        for _ in range(2000):
            v = nullvec(random.sample(F, k), p)
            if not v: continue
            fit = sum(sum(a*b for a, b in zip(v, r)) % p == 0 for r in F)
            if fit > best[0]: best = (fit, v)
        print(i, name, 'fits', best[0], '/', len(F), best[1] if best[0] >= k+2 else '')
