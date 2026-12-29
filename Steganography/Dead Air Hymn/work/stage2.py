import struct, hashlib, zlib, json
a=open('nARC.bin','rb').read()
nib=bytes(a[i]&15 for i in range(0,len(a),2))
stream=bytes((nib[i]<<4)|nib[i+1] for i in range(0,len(nib)-1,2))
recs=[]; i=0
while i+4<=len(stream) and len(recs)<55:
    n=struct.unpack('<I',stream[i:i+4])[0]; recs.append(stream[i+4:i+4+n]); i+=4+n
print(len(recs),[len(r) for r in recs][:60],i,len(stream))
def dec(seq,prev):
    c=recs[seq-1]
    ks=hashlib.shake_256(b'DH'+struct.pack('>I',seq)+prev.encode()).digest(len(c))
    return zlib.decompress(bytes(x^y for x,y in zip(c,ks)))
p=dec(1,open('dispatch.bin').read())
open('rec1.bin','wb').write(p); print(len(p)); print(p[:6000])
