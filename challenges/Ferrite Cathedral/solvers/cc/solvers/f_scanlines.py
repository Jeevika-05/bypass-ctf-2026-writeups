# Shifted Scanlines: genuine scan = reference rotated left by (symbol+1), 15 altered pixels; other scan is a mirror decoy
import json, sys, hashlib
j = json.load(open(sys.argv[1]))['observations'][0]['json']; AL = j['alphabet']; W = j['width']
out = ''
for ref, a, b in j['scans']:
    best = []
    for sc in (a, b):
        for sh in range(1, len(AL) + 1):
            rot = ref[sh % W:] + ref[:sh % W]
            mm = sum(x != y for x, y in zip(rot, sc))
            best.append((mm, sh))
    mm, sh = min(best)
    out += AL[sh - 1] if sh - 1 < len(AL) else '?'
    if mm != 15: print('mismatch count', mm, 'shift', sh)
print(out, hashlib.sha256(out.encode()).hexdigest() == j['answer_sha256'])
open(sys.argv[2], 'w').write(out)
