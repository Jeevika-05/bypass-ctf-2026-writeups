import json,base64,struct,hashlib,itertools
ev=json.load(open('page14.json'))['evidence']
card=ev[0]['json']
planes=[]
for e in ev[1:]:
    b=base64.b64decode(e['base64']); bits=[]
    for k in range(0,len(b),5):
        bit=b[k]; cnt=struct.unpack('<I',b[k+1:k+5])[0]; bits+=[bit]*cnt
    planes.append(bits)
print([len(x) for x in planes],card['size'])
smp=card['samples']
# for exported bit j (LSB-indexed), src bit i, polarity c
perm={};pol={}
for j in range(8):
    best=None
    for i in range(8):
        for c in (0,1):
            m=sum((((o>>i)&1)^c)==((x>>j)&1) for o,x in smp)
            if best is None or m>best[0]: best=(m,i,c)
    print(j,best,len(smp)); perm[j]=best[1];pol[j]=best[2]
assert sorted(perm.values())==list(range(8))
# plane k: try plane k <-> exported bit k (LSB) or bit 7-k (MSB)
for name,idx in (('lsb',lambda k:k),('msb',lambda k:7-k)):
    out=bytearray()
    for n in range(card['size']):
        x=0
        for k in range(8): x|=planes[k][n]<<idx(k)
        o=0
        for j in range(8): o|=(((x>>j)&1)^pol[j])<<perm[j]
        out.append(o)
    ok=hashlib.sha256(out).hexdigest()==card['archive_sha256']
    print(name,ok)
    if ok:
        ans=bytes(out[256:304]).decode();print(ans);open('ans/14.txt','w').write(ans)
