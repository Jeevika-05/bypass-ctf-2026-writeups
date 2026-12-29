"""Note 8: group synchronisation over Z_257 with altered edges (two-hop vote, then iterate)."""
import collections


def solve(page):
    d = page["evidence"][0]["json"]
    p, nodes, (root, value) = d["modulus"], d["nodes"], d["anchor"]
    diff = {}
    for r in d["readings"]:
        diff[r["a"], r["b"]] = r["delta"] % p
        diff[r["b"], r["a"]] = -r["delta"] % p
    phase = {root: value}
    for n in nodes:
        if n == root:
            continue
        votes = collections.Counter((value + diff[root, k] + diff[k, n]) % p
                                    for k in nodes if (root, k) in diff and (k, n) in diff)
        votes[(value + diff[root, n]) % p] += 1
        phase[n] = votes.most_common(1)[0][0]
    for _ in range(30):
        for n in nodes:
            if n != root:
                phase[n] = collections.Counter(
                    (phase[k] + diff[k, n]) % p for k in nodes if (k, n) in diff).most_common(1)[0][0]
    bad = sorted(r["id"] for r in d["readings"] if (phase[r["b"]] - phase[r["a"]] - r["delta"]) % p)
    print("altered edges:", len(bad), "of", len(d["readings"]))
    return "%s|%s" % (",".join(str(phase[n]) for n in nodes), ",".join(bad))
