#!/usr/bin/env python3
"""Recover the ROM address/data line permutation from continuity.csv + code-probe.csv.
Usage: python3 descramble.py   (run from the challenge folder, work/x = extracted zip)"""
import csv, itertools, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'work', 'x') + os.sep
rom = open(D + 'reader.bin', 'rb').read()
cont = list(csv.DictReader(open(D + 'continuity.csv')))
probe = [(int(r['address_hex'], 16), int(r['byte_hex'], 16)) for r in csv.DictReader(open(D + 'code-probe.csv'))]
known = {g: {int(r['logical']): int(r['reader']) for r in cont if r['group'] == g and r['reader'] != '?'} for g in 'AD'}

def perms(k, n):
    ul = [i for i in range(n) if i not in k]
    ur = [i for i in range(n) if i not in k.values()]
    for p in itertools.permutations(ur):
        m = dict(k); m.update(zip(ul, p))
        yield [m[i] for i in range(n)]

sols = []
dperms = list(perms(known['D'], 8))
tabs = [bytes(sum(((v >> q[i]) & 1) << i for i in range(8)) for v in range(256)) for q in dperms]
for ap in perms(known['A'], 15):
    raw = [rom[sum(((a >> i) & 1) << ap[i] for i in range(15))] for a, _ in probe]
    for q, t in zip(dperms, tabs):
        if all(t[r] == b for r, (_, b) in zip(raw, probe)):
            sols.append((ap, q, t))
print(len(sols), 'solutions')
images = {}
for ap, q, t in sols:
    img = bytes(t[rom[sum(((a >> i) & 1) << ap[i] for i in range(15))]] for a in range(32768))
    images.setdefault(img, (ap, q))
print(len(images), 'distinct images')
for n, (img, (ap, q)) in enumerate(images.items()):
    print('A', ap, 'D', q)
    open(D + 'code%d.bin' % n, 'wb').write(img)
