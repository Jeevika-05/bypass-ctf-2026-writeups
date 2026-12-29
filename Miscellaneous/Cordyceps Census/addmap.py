# usage: addmap.py "Record name" solver_path
import json, sys
m = json.load(open('solvers/map.json')); m[sys.argv[1]] = sys.argv[2]; json.dump(m, open('solvers/map.json', 'w'), indent=0)
