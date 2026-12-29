import os
#!/usr/bin/env python3
"""Match shared dispatcher tickets via the projective (Mobius) invariant.
Usage: python match.py [receipts.json] [matching.json]
Saves mapping from dispatcher0 core indices (sorted by alias) to dispatcher1/2.
"""
import json, itertools, time, sys

P = 2147483647  # TAG_FIELD (2^31 - 1)
BASE = os.path.dirname(os.path.abspath(__file__))

def make_transform(a, b, c, A, B, C):
    """Mobius map sending (a,b,c) -> (A,B,C) over F_P."""
    gamma = (b - c) % P
    delta = (b - a) % P
    alpha = (B - C) % P
    beta = (B - A) % P
    def f(x):
        if x == c:
            return C
        den0 = delta * ((x - c) % P) % P
        t = gamma * ((x - a) % P) % P * pow(den0, -1, P) % P
        tb = t * beta % P
        den = (tb - alpha) % P
        if den == 0:
            return None
        return (tb * C - alpha * A) % P * pow(den, -1, P) % P
    return f

def find_transform(S0, S1):
    n = len(S0)
    S1set = set(S1)
    invS1 = {v: k for k, v in enumerate(S1)}
    for attempt, anch_idx in enumerate(itertools.combinations(range(n), 3)):
        a, b, c = (S0[i] for i in anch_idx)
        d0 = next(S0[i] for i in range(n) if i not in anch_idx)
        gamma = (b - c) % P
        delta = (b - a) % P
        t = (gamma * ((d0 - a) % P) % P) * pow(delta * ((d0 - c) % P) % P, -1, P) % P
        t0 = time.time()
        for A, B, C in itertools.permutations(S1, 3):
            beta = (B - A) % P
            alpha = (B - C) % P
            tb = t * beta % P
            den = (tb - alpha) % P
            if den == 0:
                continue
            num = (tb * C - alpha * A) % P
            y = num * pow(den, -1, P) % P
            if y in S1set:
                f = make_transform(a, b, c, A, B, C)
                imgs = [f(x) for x in S0]
                inl = [i for i, yv in enumerate(imgs) if yv in S1set]
                print(f"  anchors {anch_idx} A,B,C=({A},{B},{C}) -> {len(inl)} inliers ({time.time()-t0:.2f}s)", flush=True)
                if len(inl) >= 60:
                    mapping = {i: invS1[imgs[i]] for i in inl}
                    return mapping, (anch_idx, (A, B, C), len(inl))
        if attempt < 5 or attempt % 10 == 0:
            print(f"  anchors {anch_idx}: no transform ({time.time()-t0:.2f}s)", flush=True)
    raise RuntimeError("no transform found")

def main():
    inp = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE, "quarantine_receipts.json")
    outp = sys.argv[2] if len(sys.argv) > 2 else os.path.join(BASE, "matching.json")
    d = json.load(open(inp))
    sets = [disp["tickets"] for disp in d["dispatchers"]]
    maps = {}
    for tgt in (1, 2):
        print(f"Finding Mobius map dispatcher 0 -> dispatcher {tgt}", flush=True)
        mapping, info = find_transform(sets[0], sets[tgt])
        print("  info:", info, "mapped:", len(mapping), flush=True)
        maps[str(tgt)] = mapping
    core_idx = sorted(set(maps["1"]) & set(maps["2"]))
    print("core indices in dispatcher0:", len(core_idx))
    assert core_idx == sorted(maps["1"]) == sorted(maps["2"]), "mismatch"
    order = sorted(core_idx, key=lambda i: sets[0][i])
    result = {
        "core_idx0_sorted_by_alias": order,
        "map0to1": {str(i): maps["1"][i] for i in order},
        "map0to2": {str(i): maps["2"][i] for i in order},
    }
    json.dump(result, open(outp, "w"))
    print("saved", outp, "first 10 order:", order[:10])

if __name__ == "__main__":
    main()
