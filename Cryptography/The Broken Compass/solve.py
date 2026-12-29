#!/usr/bin/env python3
"""The Broken Compass: rebuild the 20x20 turning grille, repair scars, read the three bursts.

Usage: python -I -X utf8 solve.py [The_Broken_Compass.html]      (standard library only)
"""
import json, os, re, sys

N = 20
DIRS = [(-1, 0), (0, 1), (1, 0), (0, -1)]


def load(path):
    html = open(path, encoding="utf-8").read()
    return json.loads(re.findall(r'<script id="puzzle-data"[^>]*>(.*?)</script>', html, re.S)[0])


def rotate_piece(p):  # same as rotatePiece() in the page: quarter turn clockwise
    return {"id": p["id"], "h": p["w"], "w": p["h"],
            "cells": [{**a, "r": a["c"], "c": p["h"] - 1 - a["r"],
                       "e": [a["e"][3], a["e"][0], a["e"][1], a["e"][2]]} for a in p["cells"]]}


def variants(p):
    out, cur = [], p
    for _ in range(4):
        out.append(cur)
        cur = rotate_piece(cur)
    return out


def assemblies(data):
    pieces = {p["id"]: variants(p) for p in data["pieces"]}
    board = [None] * (N * N)
    results = []

    def fits(piece, r0, c0):
        if r0 + piece["h"] > N or c0 + piece["w"] > N:
            return False
        for a in piece["cells"]:
            r, c = r0 + a["r"], c0 + a["c"]
            if board[r * N + c] is not None:
                return False
        for a in piece["cells"]:
            r, c = r0 + a["r"], c0 + a["c"]
            for d, (dr, dc) in enumerate(DIRS):
                edge, nr, nc = a["e"][d], r + dr, c + dc
                if not (0 <= nr < N and 0 <= nc < N):
                    if edge != "F":
                        return False
                    continue
                other = board[nr * N + nc]
                if other is not None and other[0] != piece["id"]:
                    if edge is None or edge == "F" or other[1]["e"][(d + 2) % 4] != edge:
                        return False
                elif other is None and edge == "F":
                    return False  # frame mark on an inner side
        return True

    def search(left, placed):
        if not left:
            results.append(dict(placed))
            return
        i = board.index(None)
        r0, c0 = divmod(i, N)
        for pid in sorted(left):
            for k, v in enumerate(pieces[pid]):
                if fits(v, r0, c0):
                    for a in v["cells"]:
                        board[(r0 + a["r"]) * N + c0 + a["c"]] = (pid, a)
                    placed[pid] = (k, r0, c0)
                    search(left - {pid}, placed)
                    del placed[pid]
                    for a in v["cells"]:
                        board[(r0 + a["r"]) * N + c0 + a["c"]] = None
    search(set(pieces), {})
    return pieces, results


def build_grille(pieces, placement):
    cells = {}
    for pid, (k, r0, c0) in placement.items():
        for a in pieces[pid][k]["cells"]:
            cells[(r0 + a["r"], c0 + a["c"])] = a
    assert len(cells) == N * N
    return cells


def turn(r, c, k=1):
    for _ in range(k):
        r, c = c, N - 1 - r
    return r, c


def repair(cells):
    """Each 4-cell rotation orbit must contain exactly one aperture; solve the scars from that."""
    state = {rc: a["s"] for rc, a in cells.items()}
    seen, fixed = set(), 0
    for rc in sorted(state):
        if rc in seen:
            continue
        orbit = [turn(*rc, k) for k in range(4)]
        seen.update(orbit)
        holes = [o for o in orbit if state[o] == "O"]
        scars = [o for o in orbit if state[o] == "?"]
        if len(scars) > 1:
            return None
        if scars:
            state[scars[0]] = "X" if holes else "O"
            fixed += 1
        elif len(holes) != 1:
            return None
        if scars and len([o for o in orbit if state[o] == "O"]) != 1:
            return None
    return state, fixed


def scan_path(mode):
    a = []
    if mode.startswith("spiral"):
        for q in range(10):
            b = N - 1 - q
            a += [(q, c) for c in range(q, b + 1)]
            a += [(r, b) for r in range(q + 1, b + 1)]
            a += [(b, c) for c in range(b - 1, q - 1, -1)]
            a += [(r, q) for r in range(b - 1, q, -1)]
        return [(N - 1 - r, N - 1 - c) for r, c in a] if mode.endswith("se") else a
    col, snake, se = mode.startswith("col"), "snake" in mode, mode.endswith("se")
    for i in range(N):
        for j in range(N):
            k = N - 1 - j if snake and i % 2 else j
            r, c = (k, i) if col else (i, k)
            a.append((N - 1 - r, N - 1 - c) if se else (r, c))
    return a


def read(grid, state, quarter_turns, mode):
    visible = {}
    for rc, s in state.items():
        visible[turn(*rc, quarter_turns)] = s
    return "".join(grid[r][c] for r, c in scan_path(mode) if visible[(r, c)] == "O").replace("·", " ")


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    data = load(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "The_Broken_Compass.html"))
    pieces, found = assemblies(data)
    print("edge-consistent assemblies:", len(found))
    good = []
    for placement in found:
        cells = build_grille(pieces, placement)
        rivet = [rc for rc, a in cells.items() if a.get("mark")]
        res = repair(cells)
        print({p: v for p, v in placement.items()}, "rivet", rivet, "repair", None if res is None else res[1])
        if rivet == [(0, 0)] and res and res[1] == 25:
            good.append((placement, res[0]))
    print("valid grilles:", len(good))
    placement, state = good[0]
    print("holes:", sum(s == "O" for s in state.values()))
    for r in range(N):
        print("".join("O" if state[(r, c)] == "O" else "#" for c in range(N)))
    for leaf, grid in enumerate(data["grids"]):
        for name, turns in (("0", 0), ("90", 1), ("180", 2), ("270", 3)):
            for mode in ("row-snake-nw",):
                print("leaf", leaf + 1, "turn", name, mode, "->", repr(read(grid, state, turns, mode)))
