# Decrypt record 55 (the last one) with the answers of record 54 and show it.
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'solvers'))
from common import ROOT, decrypt, recs
assert len(recs()) == 55
pt = decrypt(55, open(os.path.join(ROOT, 'answers/54.txt'), 'rb').read(), recs()[54])
open(os.path.join(ROOT, 'work/rec55.bin'), 'wb').write(pt)
print(len(pt)); print(pt[:3000])
