# Tree message registers: walk both nodes up to the LCA
def solve(rec):
    d = rec["data"]; par = d["parent"]; val = list(d["values"]); out = []
    def up(x):
        p = []
        while x != -1: p.append(x); x = par[x]
        return p
    for op in d["operations"]:
        if op[0] == "set": val[op[1]] = op[2]
        else:
            a, b = up(op[1]), up(op[2]); sa, sb = set(a), set(b)
            lca = next(x for x in a if x in sb)
            path = [x for x in a if x not in sb] + [x for x in b if x not in sa] + [lca]
            out.append([sum(val[x] for x in path), max(val[x] for x in path)])
    return out
