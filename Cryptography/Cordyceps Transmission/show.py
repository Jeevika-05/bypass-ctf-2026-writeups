# usage: show.py N [maxchars] -> decrypt folio N of work/out.bin (key: dispatch for N=1, else answers of folio N-1 in work/pages/a{N-1}.txt)
# saves work/pages/pN.raw and pN.json = list of {record,name,specification,observations}
import sys, os, json, base64, hashlib, zlib, struct
N = int(sys.argv[1]); maxc = int(sys.argv[2]) if len(sys.argv) > 2 else 300
d = json.load(open('work/out.bin'))
prev = open('work/dispatch.txt', 'rb').read() if N == 1 else open(f'work/pages/a{N-1}.txt', 'rb').read()
ct = base64.b64decode(d['archive'][N-1])
ks = hashlib.shake_256(b'SC' + struct.pack('>I', N) + prev).digest(len(ct))
try:
    pt = zlib.decompress(bytes(a ^ b for a, b in zip(ct, ks)))
except Exception as e:
    print('DECRYPT FAIL', repr(e)); sys.exit(1)
open(f'work/pages/p{N}.raw', 'wb').write(pt)
try:
    j = json.loads(pt.decode('utf-8')); recs = j['cryptograms']
except Exception as e:
    print('NOT JSON/FLAG?', repr(e), pt[:300]); sys.exit()
out = [{'record': r['record'], 'name': r['record'], 'specification': r['specification'], 'observations': r['observations']} for r in recs]
json.dump(out, open(f'work/pages/p{N}.json', 'w'), indent=1)
def trunc(o):
    if isinstance(o, str): return o if len(o) <= maxc else o[:maxc] + f'...[{len(o)}]'
    if isinstance(o, list): return [trunc(x) for x in o[:12]] + (['...%d more' % (len(o)-12)] if len(o) > 12 else [])
    if isinstance(o, dict): return {k: trunc(v) for k, v in o.items()}
    return o
for r in out:
    print('===', r['name']); print(r['specification'])
    print('OBS:', json.dumps(trunc(r['observations']), ensure_ascii=False)[:2000])
