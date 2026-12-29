#!/usr/bin/env python3
"""PALIMPSEST harness.  Plug a stepping rule into `step(state)` and run:  python3 solve.py

step(ctx) must return the list of 10 new windows after the keypress, where ctx = dict(win=[10 windows BEFORE the press], pt=plaintext letter 0..25,
tr=per-wheel (xin,xout) trace of this press, machine=M).  The harness checks:
  1) short_records.json: windows after EVERY press,
  2) samples.json: ciphertext of every letter + windows at every word end,
and, once both pass, decrypts final.json and opens flag.enc (AES-256-GCM, key per README).
"""
import json, hashlib, base64, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, 'work', 'pal') + '/'
M = json.load(open(D + 'machine.json'))
W, WI, PATH = M['wiring'], M['wiring_inverse'], M['letter_path']
ENG = [set(e) for e in M['engage']]
PAR = M['linkage']['parent']; CH = {int(k): v for k, v in M['linkage']['children'].items()}
A = lambda c: ord(c) - 65

def enc_letter(x, win):
    tr = {}
    for w in PATH:
        xin = x
        x = (W[w][(x + win[w]) % 26] - win[w]) % 26
        tr[w] = (xin, x)
    return x, tr

def dec_letter(y, win):
    for w in reversed(PATH):
        y = (WI[w][(y + win[w]) % 26] - win[w]) % 26
    return y

# ----------------------------------------------------------------------------------------------
def step(ctx):
    """PLACEHOLDER: the real stepping mechanism is still unknown (see NOTES.md). Currently 'nothing moves'."""
    return list(ctx['win'])
# ----------------------------------------------------------------------------------------------

def run_message(start, plaintext, stepper):
    win = list(start); out = []; wins = []
    for ch in plaintext:
        x, tr = enc_letter(A(ch), win)
        out.append(chr(65 + x))
        win = stepper(dict(win=win, pt=A(ch), tr=tr, machine=M))
        wins.append(list(win))
    return ''.join(out), wins

def check(stepper, verbose=True):
    bad = 0
    for r in json.load(open(D + 'short_records.json'))['records']:
        ct, wins = run_message(r['start_windows'], r['plaintext'], stepper)
        ok = (ct == r['ciphertext'] and wins == r['windows_after_each_press'])
        bad += not ok
        if verbose and not ok: print('short record FAIL', r['id'])
    nshort = bad
    for m in json.load(open(D + 'samples.json'))['messages']:
        ct, wins = run_message(m['start_windows'], m['plaintext'], stepper)
        pos = 0; ok = (ct == m['ciphertext'])
        for wl, we in zip(m['word_lengths'], m['word_end_windows']):
            pos += wl
            ok = ok and wins[pos - 1] == we
        bad += not ok
        if verbose and not ok: print('sample FAIL', m['id'])
    return bad, nshort

def decrypt_final(stepper):
    from Cryptodome.Cipher import AES
    f = json.load(open(D + 'final.json'))
    ct = f['ciphertext']; win = list(f['start_windows']); pt = []
    for c in ct:
        x = dec_letter(A(c), win)
        pt.append(chr(65 + x))
        _, tr = enc_letter(x, win)
        win = stepper(dict(win=win, pt=x, tr=tr, machine=M))
    plaintext = ''.join(pt)
    key = hashlib.sha256(b'PALIMPSEST-v1|' + plaintext.encode() + b'|' + ','.join(map(str, win)).encode()).digest()
    fe = json.load(open(D + 'flag.enc'))
    gcm = AES.new(key, AES.MODE_GCM, nonce=base64.b64decode(fe['nonce_b64']))
    flag = gcm.decrypt_and_verify(base64.b64decode(fe['ciphertext_b64']), base64.b64decode(fe['tag_b64']))
    return plaintext, win, flag

if __name__ == '__main__':
    bad, nshort = check(step)
    print('failures: short records + samples =', bad, '(short-record failures:', nshort, ')')
    if bad == 0:
        pt, win, flag = decrypt_final(step)
        print('FINAL plaintext', pt, 'end windows', win)
        print('FLAG:', flag.decode())
    else:
        print('stepping rule not correct yet - not attempting flag decryption')
