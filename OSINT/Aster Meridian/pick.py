import itertools, sys
from solve_match import search, plates, atlas, orient
R2 = dict(CD=1901,BF=784,BC=196,BE=980,AD=3136,AF=6664,BD=1960,DE=4900,AE=3332,DF=5096,AC=4900,AB=3528,CF=980,EF=980,CE=1960)
H = search()
for k in "ABCDEF": print(k, len(H[k]), [h[1:3] for h in H[k]])
for combo in itertools.product(*(H[k] for k in "ABCDEF")):
    p = {k: (h[1], h[2]) for k, h in zip("ABCDEF", combo)}
    bad = [n for n, v in R2.items() if (p[n[0]][0]-p[n[1]][0])**2 + (p[n[0]][1]-p[n[1]][1])**2 != v]
    if len(bad) <= 1:
        print("FIT", p, "bad:", bad, "orient", [h[3] for h in combo])
        for k, h in zip("ABCDEF", combo):
            w = atlas[h[1]:h[1]+11, h[2]:h[2]+11]
            import numpy as np
            print(k, "mismatch (row,col):", list(zip(*map(list, np.nonzero(w != orient(plates[k], h[3]))))))
