"""L22: 9-bit Fibonacci LFSR (output low bit, shift right, parity(state&m) into bit 8); brute-force state and mask."""


def solve(puzzle):
    seq = puzzle["data"]["sequence"]
    n = 9
    sols = []
    for m in range(1 << n):
        for s0 in range(1 << n):
            s, ok = s0, True
            for bit in seq:
                if (s & 1) != bit:
                    ok = False
                    break
                fb = bin(s & m).count("1") & 1
                s = (s >> 1) | (fb << (n - 1))
            if ok:
                sols.append([s0, m, s])
    assert len(sols) == 1, sols
    return sols[0]
