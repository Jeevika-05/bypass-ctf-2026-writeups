# Radio dispatch components: SCCs by mutual reachability
def solve(rec):
    n = rec["data"]["nodes"]; E = rec["data"]["edges"]
    def reach(s):
        seen = {s}; st = [s]
        while st:
            u = st.pop()
            for a, b in E:
                if a == u and b not in seen: seen.add(b); st.append(b)
        return seen
    R = [reach(i) for i in range(n)]; comps = []; comp = {}
    for i in range(n):
        if i not in comp:
            members = [j for j in R[i] if i in R[j]]
            for j in members: comp[j] = len(comps)
            comps.append(sorted(members))
    arcs = sorted({(comp[a], comp[b]) for a, b in E if comp[a] != comp[b]})
    return [comps, [list(a) for a in arcs]]
