import json,zlib
e=json.load(open('page08.json'))['evidence'][0]['json'];N=e['width']**2
known={int(k):v for k,v in e['known'].items()};unk=[i for i in range(N) if i not in known];ix={c:j for j,c in enumerate(unk)}
rows=[]
for p in e['parities']:
    m=0;b=p['parity']
    for c in p['cells']:
        if c in known: b^=known[c]
        else: m|=1<<ix[c]
    rows.append((m,b))
n=len(unk);piv={}
for m,b in rows:
    for c,(pm,pb) in piv.items():
        if m>>c&1: m^=pm;b^=pb
    if m==0:
        assert b==0,'inconsistent';continue
    c=m.bit_length()-1;piv[c]=(m,b)
    for c2 in list(piv):
        if c2!=c and piv[c2][0]>>c&1: piv[c2]=(piv[c2][0]^m,piv[c2][1]^b)
print(len(unk),len(piv))
assert len(piv)==n
val={c:piv[c][1] for c in piv}
img=[known.get(i) for i in range(N)]
for c,j in zip(unk,range(n)): img[c]=val[j]
s=''.join(map(str,img));print(s,zlib.crc32(s.encode())==e['checksum'])
open('ans/8.txt','w').write(s)
