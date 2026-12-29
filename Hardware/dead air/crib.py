c=bytes.fromhex('13ad3c2e0e09c80a7a24f666001101b3620b0c79be5f78bbaba414a727473065b38f')
p=b'BYPASS_CTF{'
k=bytes(x^y for x,y in zip(c,p))
print('keystream', k.hex(), 'last', hex(c[-1]^ord('}')))
def bm(s):
    n=len(s);C=[1]+[0]*n;B=C[:];L=0;m=1
    for i in range(n):
        d=s[i]
        for j in range(1,L+1): d^=C[j]&s[i-j]
        if d:
            T=C[:]
            for j in range(n+1-m): C[j+m]^=B[j]
            if 2*L<=i: L=i+1-L;B=T;m=1;continue
        m+=1
    return L,[j for j in range(L+1) if C[j]]
for name,order in (('lsb',range(8)),('msb',range(7,-1,-1))):
    s=[(b>>i)&1 for b in k for i in order]
    print(name,'linear complexity/taps',bm(s))
print('k diff ', [(k[i+1]-k[i])&255 for i in range(10)])
print('k xor  ', [hex(k[i+1]^k[i]) for i in range(10)])
