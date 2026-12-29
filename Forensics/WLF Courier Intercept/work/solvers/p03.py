import json,base64,struct,zlib,random,itertools
from collections import defaultdict
p=257
ev=json.load(open('page03.json'))['evidence']
groups=defaultdict(list)
for e in ev[1:]:
    b=base64.b64decode(e['base64']); name=e['name'].split('/')[-1][:-4]
    assert b[:10].decode()==b[:10].decode()
    groups[b[:10]].append((name,b[10],struct.unpack('>20H',b[11:])))
print({k:len(v) for k,v in groups.items()})
def interp(pts):
    n=len(pts); res=[0]*n
    for i,(xi,yi) in enumerate(pts):
        num=[1];den=1
        for j,(xj,_) in enumerate(pts):
            if j==i: continue
            num=[((num[k-1] if k>0 else 0)-xj*(num[k] if k<len(num) else 0))%p for k in range(len(num)+1)]
            den=den*(xi-xj)%p
        c=yi*pow(den,-1,p)%p
        for k in range(n): res[k]=(res[k]+c*num[k])%p
    return res
def ev_(c,x):
    r=0
    for a in reversed(c): r=(r*x+a)%p
    return r
out=[];bad=[]
random.seed(0)
for tag,sh in groups.items():
    xs=[s[1] for s in sh]; assert len(set(xs))==len(xs)
    best=None
    for comb in itertools.combinations(range(len(sh)),8):
        coefs=[interp([(sh[i][1],sh[i][2][c]) for i in comb]) for c in range(20)]
        agree=[all(ev_(coefs[c],s[1])==s[2][c] for c in range(20)) for s in sh]
        if sum(agree)>=len(sh)-2:
            best=(coefs,agree);break
    coefs,agree=best
    badg=[s[0] for s,a in zip(sh,agree) if not a]
    bad+=badg
    rows=bytearray()
    for r in range(8):
        for c in range(20):
            assert coefs[c][r]<256
            rows.append(coefs[c][r])
    out.append((tag,bytes(rows),badg,len(sh)))
    print(tag,len(sh),badg,bytes(rows)[:40])
json.dump([(t.decode(),r.hex(),b) for t,r,b,_ in out],open('p03_groups.json','w'))
# frames
fr={}
for t,r,b in json.load(open('p03_groups.json')):
    r=bytes.fromhex(r); idx,ln=r[0],r[1]
    txt=r[2:2+ln]; crc=struct.unpack('>I',r[2+ln:6+ln])[0]
    assert crc==zlib.crc32(r[:2+ln]), idx
    assert r[6+ln:]==bytes(len(r)-6-ln)
    fr[idx]=txt.decode()
assert sorted(fr)==list(range(len(fr)))
ans=''.join(fr[i] for i in sorted(fr))+'|'+','.join(sorted(bad))
print(ans); open('ans/3.txt','w').write(ans)
