import os, sys; HERE = os.path.dirname(os.path.abspath(__file__));  sys.path.insert(0, HERE)
import json, pickle
from decomp import *
d = json.load(open(os.path.join(HERE, 'instance.json')))
out = {}
for name in ('vellum', 'glass'):
    print(name)
    out[name] = decompose(d[name])
    print(len(out[name]))
pickle.dump(out, open(os.path.join(HERE, 'jets.pkl'), 'wb'))
