import json,sys,math,itertools,collections
d=json.load(open(sys.argv[1]))
B=d['bench']
# 1) best modulus by vote
best=collections.Counter()
for p in range(2,200000):
    n=sum((a*b+c-r)%p==0 for a,b,c,r in B)
    if n>2: best[p]=n
print('mod vote',best.most_common(8))
# 2) pairwise gcds
V=[a*b+c-r for a,b,c,r in B]
cnt=collections.Counter()
for x,y in itertools.combinations(V,2):
    g=math.gcd(x,y)
    if g>30000: cnt[g]+=1
print(cnt.most_common(5))
# 3) GF(2^16) reduction polynomials
def clmul(a,b):
    r=0
    while b:
        if b&1:r^=a
        a<<=1;b>>=1
    return r
def pmod(a,m):
    d=m.bit_length()
    while a.bit_length()>=d: a^=m<<(a.bit_length()-d)
    return a
res=[(sum(pmod(clmul(a,b)^c,m)==r for a,b,c,r in B),hex(m)) for m in range(1<<16,1<<17)]
res.sort(reverse=True); print('gf2',res[:4])
