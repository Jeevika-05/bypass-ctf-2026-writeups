# Adapter for Feral Circuit solvers (solvers/ff/s_*.py: solve(data) -> str). run(case) used by run_rec.py "module:func"
import sys, os, json, base64, importlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'ff')); sys.path.insert(0, HERE)
from ff_reg import REG
def run(case):
    name = case.get('record'); obs = case['observations']
    mod = REG[name]
    data = {x['name']: (x['json'] if 'json' in x else base64.b64decode(x['base64'])) for x in obs} if len(obs) > 1 else obs[0]['json']
    return importlib.import_module(mod).solve(data)
