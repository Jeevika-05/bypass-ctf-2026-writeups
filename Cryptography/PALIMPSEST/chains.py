"""Print the drive chains of chosen solved words with windows before each press."""
import json, sys
from solve import *
res = json.load(open('anychild.json'))
for k in sys.argv[1:]:
    print(k)
    for t, (old, sq) in enumerate(res[k][0]):
        chain = ' '.join(f"{w}{'+' if d>0 else '-'}{'E' if (old[w]+d)%26 in ENG[w] else '.'}" for w, d, s in sq)
        print(f'  t{t} {chain:32s} old={old} eng={"".join(str(i) if old[i] in ENG[i] else "." for i in range(10))}')
