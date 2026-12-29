"""Read the bursts with the lift order found in each previous burst. Run: python -I -X utf8 read.py [leaf scan firstTurn]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib.util
spec = importlib.util.spec_from_file_location("bc_solve", os.path.join(os.path.dirname(os.path.abspath(__file__)), "solve.py"))
bc = importlib.util.module_from_spec(spec); spec.loader.exec_module(bc)

def grille(data):
    pieces, found = bc.assemblies(data)
    for placement in found:
        cells = bc.build_grille(pieces, placement)
        res = bc.repair(cells)
        if res and res[1] == 25 and [rc for rc, a in cells.items() if a.get("mark")] == [(0, 0)]:
            return res[0]

def burst(data, state, leaf, scan, first, step=1, lifts=4):
    turns = [(first + step * i) % 4 for i in range(lifts)]
    text = "".join(bc.read(data["grids"][leaf], state, t, scan) for t in turns)
    return text.split("#")[0], text

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    data = bc.load(os.path.join(here, "The_Broken_Compass.html"))
    state = grille(data)
    leaf, scan, first = int(sys.argv[1]), sys.argv[2], int(sys.argv[3])
    step = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    msg, full = burst(data, state, leaf, scan, first, step)
    print(msg)
