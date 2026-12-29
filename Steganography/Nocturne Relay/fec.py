import re
s = open('symbols_grid2.txt').read()
sy = [m.start() for m in re.finditer('DABCA1', s)]


def bits_of(body, n):
    return [(int(c, 16) >> (3 - j)) & 1 for c in body for j in range(4)][:n]


def packets():
    out = []
    for a in sy:
        ln = s[a + 6:a + 9]
        if not re.fullmatch('[0-9A-F]{3}', ln):
            continue
        nb = int(ln, 16)
        N = 2 * nb
        nbits = 7 * N
        nsym = -(-nbits // 4)
        body = s[a + 9:a + 9 + nsym]
        if len(body) < nsym:
            continue
        out.append((a, nb, N, bits_of(body, nbits)))
    return out


if __name__ == '__main__':
    P = packets()
    print([(a, nb) for a, nb, N, b in P])
    cw = lambda b, N, i: tuple(b[r * N + i] for r in range(7))
    for a, nb, N, b in P:
        print(a, nb, [''.join(map(str, cw(b, N, i))) for i in range(min(N, 8))])
