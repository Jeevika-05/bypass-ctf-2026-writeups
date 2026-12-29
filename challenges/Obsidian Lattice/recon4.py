import json, itertools, random
exec(open('recon3.py').read().split('feat =')[0])
p = 65539
random.seed(1)
forms = {
 'mobius(y)':        lambda x,t,y,e: [1, y, e, e*y],
 'affine(y,t)':      lambda x,t,y,e: [1, y, t, e],
 'bilinear e~(y,t)': lambda x,t,y,e: [1, y, t, y*t, e],
 'mobius y, t-lin':  lambda x,t,y,e: [1, y, t, e, e*y, e*t],
 'mobius full':      lambda x,t,y,e: [1, y, t, y*t, e, e*y, e*t, e*y*t],
 'quad y':           lambda x,t,y,e: [1, y, y*y, e],
 'quad e':           lambda x,t,y,e: [1, y, e, e*e],
 'conic':            lambda x,t,y,e: [1, y, e, e*y, y*y, e*e],
 'quad y,t':         lambda x,t,y,e: [1, y, t, y*y, t*t, y*t, e],
 'mobius y, t-quad': lambda x,t,y,e: [1,t,t*t, y,y*t,y*t*t, e, e*t, e*t*t],
}
for i, s in enumerate(d['streams']):
    for name, f in forms.items():
        F = [[v % p for v in f(*r)] for r in s['calibration']]
        k = len(F[0]) - 1
        best = (0, None)
        for _ in range(1500):
            v = nullvec(random.sample(F, k), p)
            if not v: continue
            fit = sum(sum(a*b for a, b in zip(v, r)) % p == 0 for r in F)
            if fit > best[0]: best = (fit, v)
        if best[0] >= k + 2: print(i, name, 'fits', best[0], '/', len(F), best[1])
