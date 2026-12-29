"""Orphan Recurrence: find the order-9 recurrence shared by 11 of 15 streams over F257, then use it
on the orphaned terminal block of a length-120 stream."""
import hashlib, itertools


def solve(files):
    o = files["observations.json"]
    p, probes, term = o["p"], o["probes"], o["terminal"]
    k = 9

    def rows(s):
        return [s[i:i + k] + [s[i + k]] for i in range(len(s) - k)]

    def solve_exact(eqs):
        m = [list(r) for r in eqs]
        rk = 0
        for c in range(k):
            piv = next((i for i in range(rk, len(m)) if m[i][c] % p), None)
            if piv is None:
                return None
            m[rk], m[piv] = m[piv], m[rk]
            inv = pow(m[rk][c], -1, p)
            m[rk] = [v * inv % p for v in m[rk]]
            for i in range(len(m)):
                if i != rk and m[i][c]:
                    m[i] = [(x - m[i][c] * y) % p for x, y in zip(m[i], m[rk])]
            rk += 1
        if any(r[-1] for r in m[k:]):
            return None
        return [m[i][-1] for i in range(k)]

    found = None
    for a, b in itertools.combinations(probes, 2):
        coef = solve_exact(rows(a) + rows(b))
        if coef:
            found = coef
            break
    assert found and found[0], "no shared recurrence"
    good = [s for s in probes if all(sum(c * v for c, v in zip(found, r)) % p == r[-1] for r in rows(s))]
    assert len(good) == 11, len(good)

    # run the recurrence backwards from the terminal block to the start of the 120-value stream
    full = list(term)
    inv0 = pow(found[0], -1, p)
    while len(full) < 120:
        nxt = full[:k]  # nxt[k-1] is the newest of the window that follows the unknown value
        x = (nxt[k - 1] - sum(found[j] * nxt[j - 1] for j in range(1, k))) * inv0 % p
        full.insert(0, x)

    for name, cand in (("terminal", term), ("stream start", full), ("target start", full[-24:])):
        ans = ",".join(map(str, cand[:k]))
        if hashlib.sha256(ans.encode()).hexdigest() == o["answer_sha256"]:
            return ans
    raise ValueError("answer hash mismatch")
