#!/usr/bin/env python3
"""Which wiring of A12-A14 makes the captured frames consistent? Runs solve.py's equation stage for all six."""
import itertools, re, io, contextlib, os
here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, 'solve.py')).read().split('# ---- 3.')[0]
for hi in itertools.permutations((10, 13, 14)):
    s = re.sub(r'APERM = \[.*?\]', 'APERM = %r' % ([3,8,0,1,4,11,6,2,5,9,12,7] + list(hi)), src)
    for banks in ((0x73,), (0xB6,), (0x73, 0xB6)):
        t = s.replace('if p[0] not in BANK: continue', 'if p[0] not in BANK or p[0] not in %r: continue' % (banks,))
        out = io.StringIO()
        with contextlib.redirect_stdout(out): exec(t, {'__file__': os.path.join(here, 'solve.py')})
        print('A12-14', hi, 'banks', [hex(b) for b in banks], out.getvalue().splitlines()[-1])
