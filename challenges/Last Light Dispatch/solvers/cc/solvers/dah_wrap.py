# adapter: Dead Air Hymn registry solvers (fn(obs{name:json}, puzzle)) -> func(case) used by run_rec.py func adapter
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dah_solvers
def run(case):
    obs = {o['name']: o.get('json', o) for o in case['observations']}
    q = {'record': case['record'], 'specification': case['specification'], 'observations': case['observations']}
    return dah_solvers.REG[case['record']](obs, q)
