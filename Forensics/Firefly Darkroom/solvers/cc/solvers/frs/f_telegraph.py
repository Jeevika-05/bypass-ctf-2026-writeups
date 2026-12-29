import json, sys, itertools, zlib
j = json.load(open(sys.argv[1]))['observations'][0]['json']
pl = dict(j['partial_lengths']); missing = sorted(c for c, v in pl.items() if v is None)
bits = j['transmitted_bits']; N = len(bits); W = j['burst_windows']; BL = j['burst_lengths']; L = j['plaintext_length']
print(N, missing, W)
def codes(lengths):
    items = sorted(lengths.items(), key=lambda kv: (kv[1], kv[0])); out = {}; code = 0; prev = items[0][1]
    for ch, ln in items:
        code <<= (ln - prev); prev = ln; out[ch] = format(code, f'0{ln}b'); code += 1
    return out
def deint(tb):
    n = len(tb); sizes = [len(range(l, n, 4)) for l in range(4)]; lanes = []; pos = 0
    for s in sizes: lanes.append(tb[pos:pos + s]); pos += s
    raw = [''] * n
    for l in range(4):
        for i, b in enumerate(lanes[l]): raw[4 * i + l] = b
    return ''.join(raw)
def decode(raw, cd):
    inv = {v: k for k, v in cd.items()}; out = []; cur = ''
    for b in raw:
        cur += b
        if cur in inv: out.append(inv[cur]); cur = ''
        if len(out) > L: return None
    return ''.join(out) if not cur and len(out) == L else None
def flip(s, start, ln):
    return s[:start] + ''.join('1' if c == '0' else '0' for c in s[start:start + ln]) + s[start + ln:]
opts = [[(s, ln) for ln in BL for s in range(w[0], w[1] - ln + 1)] for w in W]
sols = []
for perm in itertools.permutations(j['erased_length_multiset']):
    lengths = dict(pl); lengths.update(dict(zip(missing, perm)))
    try: cd = codes(lengths)
    except Exception: continue
    if any(len(set(map(len, [v]))) == 0 for v in cd.values()): continue
    for (s1, l1) in opts[0]:
        t1 = flip(bits, s1, l1)
        for (s2, l2) in opts[1]:
            t2 = flip(t1, s2, l2); msg = decode(deint(t2), cd)
            if msg is not None and zlib.crc32(msg.encode()) == j['crc32']: sols.append((msg, (s1, l1), (s2, l2), dict(zip(missing, perm))))
print(len(sols))
msg, b1, b2, mp = sols[0]
ans = f"{msg}|{b1[0]}:{b1[1]},{b2[0]}:{b2[1]}|" + ','.join(f'{c}:{mp[c]}' for c in missing); print(ans)
open(sys.argv[2], 'w').write(ans)
