import json,random,itertools,zlib
e=json.load(open('page10.json'))['evidence'][0]['json']
ex=e['examples'];ct=e['ciphertext']
mons=[()]+[(i,) for i in range(8)]+list(itertools.combinations(range(8),2))
def feat(x):
    m=0
    for k,mo in enumerate(mons):
        if all((x>>i)&1 for i in mo): m|=1<<k
    return m
F={x:feat(x) for x in range(256)}
def solve(rows):
    piv={}
    for m,b in rows:
        for c,(pm,pb) in piv.items():
            if m>>c&1: m^=pm;b^=pb
        if m==0:
            if b: return None
            continue
        c=m.bit_length()-1
        for c2 in list(piv):
            if piv[c2][0]>>c&1: piv[c2]=(piv[c2][0]^m,piv[c2][1]^b)
        piv[c]=(m,b)
    if len(piv)<len(mons): return None
    return sum(piv[c][1]<<c for c in piv)
def evalf(co,x): return bin(co&F[x]).count('1')&1
random.seed(5);funcs=[]
for bit in range(8):
    data=[(x,(y>>bit)&1) for x,y in ex];best=None
    for _ in range(6000):
        sub=random.sample(data,37)
        co=solve([(F[x],b) for x,b in sub])
        if co is None: continue
        mism=sum(evalf(co,x)!=b for x,b in data)
        if best is None or mism<best[0]: best=(mism,co)
    print(bit,best[0]);funcs.append(best[1])
S=[sum(evalf(funcs[b],x)<<b for b in range(8)) for x in range(256)]
print('perm',len(set(S))==256)
# errors per sample
print('samples w/ >1 wrong bit',sum(bin(S[x]^y).count('1')>1 for x,y in ex))
inv={y:x for x,y in enumerate(S)}
pt=bytes(inv[c] for c in ct);print(pt,zlib.crc32(pt)==e['crc32'])
ans=pt.decode()+'|'+''.join('%02x'%v for v in S);print(ans[:120]);open('ans/10.txt','w').write(ans)
