"""Factor p-1 (the group order) with Pollard rho (Brent), falling back to sympy ECM."""
import json, math, pathlib, random, sys, time
from sympy import isprime
from sympy.ntheory import ecm

p = json.loads((pathlib.Path(__file__).parent / "beacon.json").read_text())["p"]


def brent(n, max_iter):
    y, c, m = random.randrange(1, n), random.randrange(1, n), 512
    g = r = q = 1
    done = 0
    while g == 1:
        x = y
        for _ in range(r):
            y = (y * y + c) % n
        k = 0
        while k < r and g == 1:
            ys = y
            for _ in range(min(m, r - k)):
                y = (y * y + c) % n
                q = q * abs(x - y) % n
            g = math.gcd(q, n)
            k += m
        done += r
        r *= 2
        if done > max_iter:
            break
    if g == n:
        g = 1
        while g == 1:
            ys = (ys * ys + c) % n
            g = math.gcd(abs(x - ys), n)
    return g if 1 < g < n else None


t0 = time.time()
todo, factors = [p - 1], []
while todo:
    n = todo.pop()
    if n == 1:
        continue
    if isprime(n):
        factors.append(n)
        print(f"prime {n} ({n.bit_length()} bits) t={time.time()-t0:.0f}s", flush=True)
        continue
    f = 2 if n % 2 == 0 else brent(n, 4_000_000)
    if f is None:
        print(f"rho gave up on {n.bit_length()}-bit cofactor, trying ECM", flush=True)
        f = next(iter(ecm(n)))
    todo += [f, n // f]

factors.sort()
assert math.prod(factors) == p - 1
print("factors:", factors)
(pathlib.Path(__file__).parent / "factors.json").write_text(json.dumps(factors))
