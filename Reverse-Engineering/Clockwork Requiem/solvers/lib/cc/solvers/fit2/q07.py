"""Batch 7: residue clock bank with corrupt channels (CRT subset search) and the packed-instruction VM."""
import base64, collections, hashlib, itertools, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common

vm = common.load("q03")   # fwd/inv/NAMES for the 8-bit register VM


def residue(case):
    cap, cal = (o["json"] for o in case["observations"])
    got = {r["channel"]: r["captured"] for r in cap["records"]}
    res = []  # (modulus, x mod p, channel)
    for ch in cal["channels"]:
        p, vecs = ch["modulus"], ch["test_vectors"]
        votes = collections.Counter()
        for (n1, r1), (n2, r2) in itertools.combinations(vecs, 2):
            if (n1 - n2) % p:
                g = (r1 - r2) * pow(n1 - n2, -1, p) % p
                votes[(g, (r1 - g * n1) % p)] += 1
        (g, b), _ = votes.most_common(1)[0]
        agree = sum((g * n + b) % p == r for n, r in vecs)
        assert g and agree == len(vecs) - cal["faults_per_channel"], (ch["channel"], agree)
        res.append((p, (got[ch["channel"]] - b) * pow(g, -1, p) % p, ch["channel"]))
    limit = 1 << cap["bit_limit"]
    rng = random.Random(3)
    need = 16
    for _ in range(200000):
        sub = rng.sample(res, need)
        x, mod = 0, 1
        for p, r, _ in sub:
            x += mod * ((r - x) * pow(mod, -1, p) % p)
            mod *= p
        if x < limit and mod > limit:
            agree = [c for p, r, c in res if x % p == r]
            if len(agree) == len(res) - cap["faults"]:
                if hashlib.sha256(x.to_bytes(19, "big")).hexdigest() == cap["sha256"]:
                    bad = sorted(c for p, r, c in res if x % p != r)
                    return "%d|%s" % (x, ",".join(bad))
    raise ValueError("no consistent integer")


def packed(case):
    fx, tr, prog, term = (o.get("json", o.get("base64")) for o in case["observations"])
    # 1. field order and masks from the assembler fixtures (majority vote)
    order, masks = [], []
    for i in range(3):
        best = None
        for f in range(3):
            c = collections.Counter(bytes.fromhex(x["packed"])[i] ^ x["logical"][f] for x in fx["fixtures"])
            (m, n), = c.most_common(1)
            if best is None or n > best[0]:
                best = (n, f, m)
        order.append(best[1]); masks.append(best[2])
    assert sorted(order) == [0, 1, 2], order

    def unpack(raw):
        out = []
        for k in range(0, len(raw), 3):
            rec = raw[k:k + 3]
            logical = [0, 0, 0]
            for i in range(3):
                logical[order[i]] = rec[i] ^ masks[i]
            out.append(logical)
        return out
    traces = [(bytes.fromhex(t["before"]), unpack(bytes.fromhex(t["packed_stream"])), bytes.fromhex(t["exported_after"]))
              for t in tr["traces"]]
    n = tr["registers"]
    codes = sorted({i[0] for _, ins, _ in traces for i in ins})
    assert len(codes) == 7, codes
    good = []
    for perm_ops in itertools.permutations(vm.NAMES):
        op = dict(zip(codes, perm_ops))
        cands = [set(range(n)) for _ in range(n)]
        ok = True
        for before, ins, ex in traces:
            r = list(before)
            for c, a, b in ins:
                vm.fwd(op[c], r, a, b)
            for s in range(n):
                cands[s] = {c for c in cands[s] if r[c] == ex[s]}
                if not cands[s]:
                    ok = False
                    break
            if not ok:
                break
        if ok and all(len(c) == 1 for c in cands):
            perm = [next(iter(c)) for c in cands]
            if len(set(perm)) == n:
                good.append((op, perm))
    assert len(good) == 1, len(good)
    op, perm = good[0]
    ins = unpack(base64.b64decode(prog))
    exp = bytes.fromhex(term["exported"])
    r = [0] * n
    for s in range(n):
        r[perm[s]] = exp[s]
    for c, a, b in reversed(ins):
        vm.inv(op[c], r, a, b)
    return "%s|%s|%s|%s|%s" % (bytes(r).hex(), ",".join(map(str, order)), ",".join(map(str, masks)),
                               ",".join(map(str, perm)), ",".join("%d:%s" % (c, op[c]) for c in sorted(op)))


SOLVERS = [residue, packed]
