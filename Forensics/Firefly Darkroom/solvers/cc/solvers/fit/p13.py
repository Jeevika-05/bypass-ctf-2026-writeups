"""L13: GF(2)[x]/(m) arithmetic; undo multiplication by the kernel with its inverse."""


def deg(a):
    return a.bit_length() - 1


def mulmod(a, b, m):
    r = 0
    while b:
        if b & 1:
            r ^= a
        b >>= 1
        a <<= 1
        if deg(a) == deg(m):
            a ^= m
    return r


def pdivmod(a, b):
    q = 0
    while a and deg(a) >= deg(b):
        s = deg(a) - deg(b)
        q ^= 1 << s
        a ^= b << s
    return q, a


def pmul(a, b):
    r = 0
    while b:
        if b & 1:
            r ^= a
        a <<= 1
        b >>= 1
    return r


def inverse(a, m):
    r0, r1, s0, s1 = m, a, 0, 1
    while r1:
        q, r = pdivmod(r0, r1)
        r0, r1, s0, s1 = r1, r, s1, s0 ^ pmul(q, s1)
    assert r0 == 1, "kernel is not a unit"
    return pdivmod(s0, m)[1]


def solve(puzzle):
    d = puzzle["data"]
    m, k = d["modulus"], d["kernel"]
    inv = inverse(k, m)
    assert mulmod(k, inv, m) == 1
    return [mulmod(y, inv, m) for y in d["outputs"]]
