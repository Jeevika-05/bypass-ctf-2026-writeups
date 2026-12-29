# The lower QR is wrapped round a pole, so fit a 33x33 (version 4) grid with a homography
# plus sine-shaped curvature terms, then decode the sampled modules.
# run: uv run --no-project --with zxing-cpp --with pillow --with numpy python solve.py somewhere.png
import sys, zxingcpp, numpy as np
from PIL import Image, ImageFilter
photo = Image.open(sys.argv[1]).convert('L')
N = 33

known = {}                                   # fixed modules: finders, timing, alignment
for ox, oy in ((0,0),(N-7,0),(0,N-7)):
    for y in range(-1,8):
        for x in range(-1,8):
            if 0 <= ox+x < N and 0 <= oy+y < N:
                known[(ox+x,oy+y)] = max(abs(x-3), abs(y-3)) not in (2,4)
for i in range(8, N-8):
    known[(i,6)] = known[(6,i)] = i % 2 == 0
for y in range(-2,3):
    for x in range(-2,3):
        known[(26+x,26+y)] = max(abs(x),abs(y)) != 1
kx = np.array([p[0] for p in known])+.5; ky = np.array([p[1] for p in known])+.5
sign = np.array([-1.0 if b else 1.0 for b in known.values()])
gy, gx = np.mgrid[0:N,0:N]; gx = gx.ravel()+.5; gy = gy.ravel()+.5

def warp(c, k, x, y):
    A, b = [], []
    for (p,q),(u,v) in zip([(0,0),(N,0),(0,N),(N,N)], c):
        A += [[p,q,1,0,0,0,-u*p,-u*q], [0,0,0,p,q,1,-v*p,-v*q]]; b += [u,v]
    H = np.append(np.linalg.solve(A,b),1).reshape(3,3)
    w = H[2,0]*x + H[2,1]*y + H[2,2]
    u = (H[0,0]*x + H[0,1]*y + H[0,2])/w
    v = (H[1,0]*x + H[1,1]*y + H[1,2])/w
    s1, s2 = np.sin(np.pi*x/N), np.sin(2*np.pi*x/N)
    t1 = np.sin(np.pi*y/N)
    u = u + k[0]*s1 + k[1]*s2 + k[4]*t1
    v = v + k[2]*s1 + k[3]*s2 + k[5]*t1
    return u, v

def sample(g, c, k, x, y):
    u, v = warp(c, k, x, y); u = u-.5; v = v-.5
    i, j = u.astype(int), v.astype(int); a, b = u-i, v-j
    return g[j,i]*(1-a)*(1-b) + g[j,i+1]*a*(1-b) + g[j+1,i]*(1-a)*b + g[j+1,i+1]*a*b

def fit(g, thr, seed):
    def score(p):
        c, k = p[:8].reshape(4,2), p[8:]
        fixed = np.mean(np.tanh((sample(g,c,k,kx,ky)-thr)/30)*sign)
        crisp = np.mean(np.abs(np.tanh((sample(g,c,k,gx,gy)-thr)/30)))
        return fixed + 1.5*crisp
    rng = np.random.default_rng(seed)
    p = np.array([187.6,355.6, 290.1,353.1, 190.1,457.2, 291.1,455.1, 0,0,0,0,0,0], float)
    if seed: p[8:] = rng.uniform(-2,2,6)
    best, step = score(p), 2.0
    while step > .04:
        moved = False
        for i in range(len(p)):
            for d in (step,-step):
                q = p.copy(); q[i] += d
                s = score(q)
                if s > best: p, best, moved = q, s, True
        if not moved: step /= 2
    return best, p

def decode(vals):
    for t in range(60,171,4):
        m = np.full((N+8,N+8), 255, np.uint8)
        m[4:-4,4:-4] = np.where(vals.reshape(N,N) < t, 0, 255)
        big = m.repeat(8,0).repeat(8,1)
        r = zxingcpp.read_barcodes(Image.fromarray(big), is_pure=True)
        if r:
            Image.fromarray(big).save('work/qr_clean.png'); return t, r[0].text

for amount in (0, 100, 200, 300):
    im = photo.filter(ImageFilter.UnsharpMask(radius=1.2, percent=amount, threshold=0)) if amount else photo
    g = np.array(im, float)
    for seed in range(6):
        sc, p = fit(g, 105, seed)
        c, k = p[:8].reshape(4,2), p[8:]
        acc = np.mean((sample(g,c,k,kx,ky) < 105) == (sign < 0))
        stack = [sample(g,c,k,gx+dx,gy+dy) for dx in (-.15,0,.15) for dy in (-.15,0,.15)]
        for vals in (np.median(stack,axis=0), stack[4]):
            r = decode(vals)
            if r:
                print('sharpen', amount, 'seed', seed, 'threshold', r[0]); print('DECODED:', repr(r[1])); sys.exit()
        print('sharpen', amount, 'seed', seed, 'score', round(float(sc),3), 'fixed', round(float(acc),3), 'curve', k.round(1).tolist(), flush=True)
print('no decode')
