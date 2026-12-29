import json, math, collections
d = json.load(open('work/Obsidian_Lattice.json'))
def primes(n):
    return [p for p in range(2, n) if all(p % q for q in range(2, int(p**.5)+1))]
top = max(max(r) for r in d['bench'])
score = collections.Counter({p: sum((a*b+c-r) % p == 0 for a,b,c,r in d['bench']) for p in primes(65537+1) if p > 60000})
print(top, score.most_common(5))
for p,_ in score.most_common(1):
    print([i for i,(a,b,c,r) in enumerate(d['bench']) if (a*b+c-r) % p])

# No prime fits any row, so treat the field as GF(2^16): + is XOR, * is carry-less.
def clmul(a, b):
    r = 0
    while b:
        if b & 1: r ^= a
        a <<= 1; b >>= 1
    return r
def pmod(a, m):
    while a.bit_length() >= m.bit_length():
        a ^= m << (a.bit_length() - m.bit_length())
    return a
sc = collections.Counter()
for m in range(1 << 16, 1 << 17):
    sc[m] = sum(pmod(clmul(a,b) ^ c ^ r, m) == 0 for a,b,c,r in d['bench'])
for m, s in sc.most_common(3):
    print('poly', hex(m), 'fits', s, '/', len(d['bench']), 'bad rows', [i for i,(a,b,c,r) in enumerate(d['bench']) if pmod(clmul(a,b)^c^r, m)])
