import pickle, hashlib, zlib, struct, sys
recs=pickle.load(open('work/recs.pkl','rb'))
prev=open('work/dispatch.bin','rb').read()
def dec(seq,prev,ct):
    ks=hashlib.shake_256(b'FC'+struct.pack('>I',seq)+prev).digest(len(ct))
    return zlib.decompress(bytes(a^b for a,b in zip(ct,ks)))
pt=dec(1,prev,recs[0])
print(len(pt)); print(pt[:600])
open('work/rec1.bin','wb').write(pt)
