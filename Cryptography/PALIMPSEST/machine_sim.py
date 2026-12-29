#!/usr/bin/env python3
"""PALIMPSEST: reconstructed stepping mechanism + verification + final decryption.

Hidden state: windows w[10], per-wheel direction D[c] (+1 initially), pointer q (initially 7).
Press with plaintext letter p (encryption/decryption uses the windows BEFORE the press):
  seed = (p + w[q]) % 10; walk from seed:
    step wheel cur by D[cur]; if it was driven by wheel `drv` (previous wheel of the walk) and
    its new window < w[drv] (drv already stepped): D[cur] = -D[cur]   (applies to its NEXT step)
    next wheel: if new window in engage[cur]: parent (if exists and unvisited) else stop;
                else children: none -> stop; one child -> it; two children -> first if D[cur]==+1 else second;
                stop if the chosen wheel was already visited.
  q = last wheel of the walk.
Run: python3 machine_sim.py   (from the challenge folder)
"""
import json, hashlib, base64, sys

D_ = 'work/pal/'
M = json.load(open(D_ + 'machine.json'))
E = [set(x) for x in M['engage']]
PAR = M['linkage']['parent']
CH = {int(k): v for k, v in M['linkage']['children'].items()}
W = M['wiring']; WI = M['wiring_inverse']; PATH = M['letter_path']


def enc(w, x):
    for k in PATH:
        x = (W[k][(x + w[k]) % 26] - w[k]) % 26
    return x


def dec(w, y):
    for k in reversed(PATH):
        y = (WI[k][(y + w[k]) % 26] - w[k]) % 26
    return y


class Machine:
    def __init__(self, windows, q=7, dirs=None):
        self.w = list(windows); self.q = q; self.D = list(dirs) if dirs else [1] * 10

    def press(self, p):
        w, D = self.w, self.D
        cur = (p + w[self.q]) % 10
        vis = {cur}; drv = None
        while True:
            w[cur] = (w[cur] + D[cur]) % 26
            if drv is not None and w[cur] < w[drv]:
                D[cur] = -D[cur]
            if w[cur] in E[cur]:
                nxt = PAR[cur] if PAR[cur] >= 0 else None
            else:
                kids = CH[cur]
                if not kids: nxt = None
                elif len(kids) == 1: nxt = kids[0]
                else: nxt = kids[0] if D[cur] == 1 else kids[1]
            if nxt is None or nxt in vis:
                self.q = cur; return
            vis.add(nxt); drv = cur; cur = nxt

    def encrypt(self, text):
        out = []
        for ch_ in text:
            p = ord(ch_) - 65
            out.append(chr(enc(self.w, p) + 65)); self.press(p)
        return ''.join(out)

    def decrypt(self, text):
        out = []
        for ch_ in text:
            p = dec(self.w, ord(ch_) - 65)
            out.append(chr(p + 65)); self.press(p)
        return ''.join(out)


def verify():
    ok = True
    recs = json.load(open(D_ + 'short_records.json'))['records']
    for r in recs:
        m = Machine(r['start_windows'])
        for i, (p, c) in enumerate(zip(r['plaintext'], r['ciphertext'])):
            got = chr(enc(m.w, ord(p) - 65) + 65)
            m.press(ord(p) - 65)
            if got != c or m.w != r['windows_after_each_press'][i]:
                ok = False; print('calibration FAIL', r['id'], i, got, c, m.w, r['windows_after_each_press'][i]); break
    print('calibration records checked:', len(recs), 'all ok' if ok else 'FAILED')
    for s in json.load(open(D_ + 'samples.json'))['messages']:
        m = Machine(s['start_windows']); t = 0; good = True
        ct = ''
        for wi, L in enumerate(s['word_lengths']):
            ct += m.encrypt(s['plaintext'][t:t + L]); t += L
            if m.w != s['word_end_windows'][wi]:
                good = False; print('  word-end window mismatch', s['id'], 'word', wi); break
        good = good and ct == s['ciphertext']
        print(s['id'], 'ciphertext+word-end windows', 'OK' if good else 'FAIL')
        ok = ok and good
    return ok


if __name__ == '__main__':
    ok = verify()
    if ok:
        fin = json.load(open(D_ + 'final.json'))
        m = Machine(fin['start_windows'])
        pt = m.decrypt(fin['ciphertext'])
        wins = ','.join(str(x) for x in m.w)
        print('final plaintext:', pt)
        print('final windows  :', wins)
        fe = json.load(open(D_ + 'flag.enc'))
        print('flag.enc keys  :', list(fe.keys()))
        key = hashlib.sha256(b'PALIMPSEST-v1|' + pt.encode() + b'|' + wins.encode()).digest()
        from Cryptodome.Cipher import AES
        g = lambda k: base64.b64decode(fe[k])
        try:
            c = AES.new(key, AES.MODE_GCM, nonce=g('nonce_b64'))
            print('FLAG:', c.decrypt_and_verify(g('ciphertext_b64'), g('tag_b64')).decode())
        except Exception as e:
            print('AES-GCM failed:', e)
