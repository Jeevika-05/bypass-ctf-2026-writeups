def solvable(vecs, ys):
    basis = {}
    for v, y in zip(vecs, ys):
        x = v << 1 | y
        while x >> 1:
            p = x.bit_length() - 1
            if p in basis: x ^= basis[p]
            else: basis[p] = x; break
        else:
            if x & 1: return False, len(basis)
    return True, len(basis)
