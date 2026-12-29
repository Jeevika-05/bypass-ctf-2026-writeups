import json, sys, hashlib, itertools
j = json.load(open(sys.argv[1]))['observations'][0]['json']
rows = j['rows']; AL = j['alphabet']; W = j['width']
def build(unmask, rev_parity):
    img = {}
    for y, px, m in rows:
        v = [p ^ (m ^ 17) for p in px] if unmask else list(px)
        if (y % 2) == rev_parity: v = v[::-1]
        img[y] = v
    return [v for y in sorted(img) for v in img[y]]
ok = []
for unmask, par in itertools.product((True, False), (1, 0)):
    flat = build(unmask, par)
    if max(flat) > 31: continue
    msg = ''.join(AL[flat[i]] for i in j['indices'])
    good = hashlib.sha256(msg.encode()).hexdigest() == j['answer_sha256']
    print(unmask, par, msg, good)
    if good: ok.append(msg)
if ok: open(sys.argv[2], 'w').write(ok[0])
