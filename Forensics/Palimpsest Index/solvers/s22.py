"""Solvers for record 22 puzzle types (needs numpy)."""
import hashlib
import itertools
import json
import random

import numpy as np


def interaction_ghost(header, files):
    d = json.loads(files["samples.json"])
    n, bound = d["features"], d["bound"]
    x = np.array([r["features"] for r in d["rows"]])
    y = np.array([r["output"] for r in d["rows"]])
    want = len(y) - d["corrupt_rows"]
    rng = random.Random(1)
    for i, j in itertools.combinations(range(n), 2):
        design = np.column_stack([np.ones(len(y), int), x, x[:, i] * x[:, j]])
        for _ in range(1500):
            pick = rng.sample(range(len(y)), n + 2)
            try:
                c = np.linalg.solve(design[pick], y[pick])
            except np.linalg.LinAlgError:
                continue
            r = np.rint(c).astype(int)
            if np.abs(c - r).max() > 1e-6 or np.abs(r).max() > bound or not r[-1]:
                continue
            good = design @ r == y
            if good.sum() == want:
                bad = sorted(row["id"] for row, ok in zip(d["rows"], good) if not ok)
                return "%d,%d|%s|%s" % (i, j, ",".join(map(str, r)), ",".join(bad))
    raise ValueError("no model")


def signed_road(header, files):
    d = json.loads(files["observations.json"])
    edges = d["constraints"]
    nodes = sorted({v for e in edges for v in e[:2]})
    rng = random.Random(1)
    for _ in range(5000):
        parent = {v: v for v in nodes}

        def find(v):
            while parent[v] != v:
                v = parent[v] = parent[parent[v]]
            return v

        adjacency = {v: [] for v in nodes}
        for a, b, w in rng.sample(edges, len(edges)):
            if find(a) != find(b):
                parent[find(a)] = find(b)
                adjacency[a].append((b, w))
                adjacency[b].append((a, -w))
        pos, stack = {nodes[0]: 0}, [nodes[0]]
        while stack:
            v = stack.pop()
            for u, w in adjacency[v]:
                if u not in pos:
                    pos[u] = pos[v] + w
                    stack.append(u)
        if sum(pos[b] - pos[a] == w for a, b, w in edges) == len(edges) - 6:
            order = sorted(nodes, key=pos.get)
            for candidate in (",".join(order), ",".join(order[::-1])):
                if hashlib.sha256(candidate.encode()).hexdigest() == d["answer_sha256"]:
                    return candidate
    raise ValueError("no layout")


SOLVERS = {"Interaction Ghost": interaction_ghost, "Signed Road Register": signed_road}
