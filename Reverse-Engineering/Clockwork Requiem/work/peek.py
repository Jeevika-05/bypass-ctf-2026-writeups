import sys, struct, hashlib, zlib, json
d = open('work/arcv.bin','rb').read()
recs=[]; o=0
while o < len(d):
    n=struct.unpack('>I',d[o:o+4])[0]; recs.append(d[o+4:o+4+n]); o+=4+n
print(len(recs), [len(r) for r in recs[:5]])
prev = open('work/dispatch.bin','rb').read()
ks = hashlib.shake_256(b'CR'+struct.pack('>I',1)+prev).digest(len(recs[0]))
pt = zlib.decompress(bytes(a^b for a,b in zip(recs[0],ks)))
open('work/rec1.bin','wb').write(pt)
print(len(pt), pt[:4000])
