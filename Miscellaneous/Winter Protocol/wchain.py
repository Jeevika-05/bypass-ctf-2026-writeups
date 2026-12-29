import json, hashlib, zlib, base64, os

HERE = os.path.dirname(os.path.abspath(__file__))
WP_PATH = "/media/sf_Kali__shared/bypass-ctf/challenges/Winter Protocol/Winter_Protocol.txt"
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
