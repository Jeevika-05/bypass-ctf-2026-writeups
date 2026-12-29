import struct, json, hashlib, zlib, pickle, os, subprocess
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
def parse(pt):
    assert pt[:4]==b'FWR3'; p=4; out=[]
    while p<len(pt):
        kind=pt[p:p+4]; n=struct.unpack('>I',pt[p+4:p+8])[0]; body=pt[p+8:p+8+n]; p+=8+n
        out.append((kind, body.decode() if kind==b'SPEC' else json.loads(body)))
    return out
def tasks(pt):
    items=parse(pt); res=[]
    for i in range(0,len(items),2):
        res.append((items[i][1], items[i+1][1]))
    return res
def decrypt(seq,prev,ct):
    ks=hashlib.shake_256(b'FC'+struct.pack('>I',seq)+prev).digest(len(ct))
    return zlib.decompress(bytes(a^b for a,b in zip(ct,ks)))
def recs(): return pickle.load(open(os.path.join(ROOT,'work/recs.pkl'),'rb'))
