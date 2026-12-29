"""First look at the modulus: primality, small factors, Fermat closeness, perfect power."""
import json, math, pathlib, random

d = json.loads((pathlib.Path(__file__).parent / "beacon.json").read_text())
p, A = d["p"], d["A"]


def is_prime(n, rounds=40):
    if n < 2:
        return False
    for q in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n % q == 0:
            return n == q
    s, t = 0, n - 1
    while t % 2 == 0:
        s, t = s + 1, t // 2
    for _ in range(rounds):
        x = pow(random.randrange(2, n - 1), t, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def small_factors(n, limit=10**7):
    out = []
    q = 2
    while q < limit and q * q <= n:
        while n % q == 0:
            out.append(q)
            n //= q
        q += 1 if q == 2 else 2
    return out, n


print("bits:", p.bit_length(), "prime:", is_prime(p))
for name, n in (("p", p), ("p-1", p - 1)):
    f, rest = small_factors(n)
    print(name, "small factors:", f, "| cofactor bits:", rest.bit_length(), "prime:", is_prime(rest))
r = math.isqrt(p)
print("square:", r * r == p)
a = r + 1
for i in range(200000):
    b2 = a * a - p
    b = math.isqrt(b2)
    if b * b == b2:
        print("Fermat:", a - b, a + b)
        break
    a += 1
else:
    print("Fermat: nothing")
