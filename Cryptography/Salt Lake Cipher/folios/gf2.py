"""GF(2) linear systems; rows are int bit masks."""


def solve(eqs, n):
    """eqs = [(mask, rhs)] -> unique solution as int, or None."""
    piv = {}
    for mask, rhs in eqs:
        while mask:
            b = mask.bit_length() - 1
            if b not in piv:
                piv[b] = (mask, rhs)
                break
            mask, rhs = mask ^ piv[b][0], rhs ^ piv[b][1]
        else:
            if rhs:
                return None
    if len(piv) < n:
        return None
    x = 0
    for b in sorted(piv):
        mask, rhs = piv[b]
        v = rhs ^ (bin(mask & x).count("1") & 1)
        x |= v << b
    return x
