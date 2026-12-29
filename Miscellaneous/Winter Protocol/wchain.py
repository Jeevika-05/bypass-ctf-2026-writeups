import os, glob as _glob
_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = _HERE
while not os.path.isfile(os.path.join(_REPO, "README.md")) and os.path.dirname(_REPO) != _REPO:
    _REPO = os.path.dirname(_REPO)
def _ch(rel):
    """Path inside another challenge folder of this repo (<Category>/<challenge>/...)."""
    name, _, rest = rel.partition("/")
    hit = _glob.glob(os.path.join(_REPO, "*", name))
    return os.path.join(hit[0] if hit else os.path.join(_REPO, name), *rest.split("/"))
import json, hashlib, zlib, base64, os

HERE = os.path.dirname(os.path.abspath(__file__))
WP_PATH = _ch("Winter Protocol/Winter_Protocol.txt")
L = open(WP_PATH).read().split('\n')
HDR = json.loads(L[0])
DOMAIN = HDR['archive-record']['domain'].encode()
LINES = {}
for line in L[1:]:
    if not line.strip():
        continue
    s, blob = line.split('|', 1)
    LINES[int(s)] = blob


def decrypt(seq, previous):
    blob = LINES[seq]
    raw = base64.b85decode(blob)
    k = hashlib.shake_256(DOMAIN + seq.to_bytes(4, 'big') + previous.encode()).digest(len(raw))
    pt = bytes(x ^ y for x, y in zip(raw, k))
    return zlib.decompress(pt)


def load_prev_answers(n):
    """load aN.json (list of answer strings) for record n, joined by LF."""
    af = os.path.join(HERE, f'a{n}.json')
    ans = json.load(open(af))
    return '\n'.join(ans)
