import json, sys, hashlib
j = json.load(open(sys.argv[1]))['observations'][0]['json']; pr = j['probes']; tg = j['target']
bit = lambda v, i: (v >> i) & 1
perm = []; mask = []
for jx in range(32):
    best = max(((sum(1 for a, b in pr if bit(b, jx) == bit(a, i) ^ m), i, m) for i in range(32) for m in (0, 1)))
    perm.append(best[1]); mask.append(best[2]); 
print(perm, mask, len(set(perm)))
def inv(y):
    x = 0
    for jx in range(32): x |= (bit(y, jx) ^ mask[jx]) << perm[jx]
    return x
bad = sum(1 for a, b in pr if sum(1 for jx in range(32) if bit(b, jx) != bit(a, perm[jx]) ^ mask[jx]) != 0); print('probes with mismatch', bad)
data = b''.join(inv(y).to_bytes(4, 'little') for y in tg); print(data)
msg = data.rstrip(b'\0').decode(); ok = hashlib.sha256(msg.encode()).hexdigest() == j['answer_sha256']; print(ok, msg)
if ok: open(sys.argv[2], 'w').write(msg)
