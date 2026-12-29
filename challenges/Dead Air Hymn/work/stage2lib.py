import struct, json
a=open('nARC.bin','rb').read()
nib=bytes(a[i]&15 for i in range(0,len(a),2))
stream=bytes((nib[i]<<4)|nib[i+1] for i in range(0,len(nib)-1,2))
recs=[]; i=0
while i+4<=len(stream) and len(recs)<55:
    n=struct.unpack('<I',stream[i:i+4])[0]; recs.append(stream[i+4:i+4+n]); i+=4+n
def items(p):
    assert p[:4]==b'NRC4'
    i=4; out=[]
    while i<len(p):
        n=struct.unpack('<I',p[i:i+4])[0]; out.append(json.loads(p[i+4:i+4+n])); i+=4+n
    return out
