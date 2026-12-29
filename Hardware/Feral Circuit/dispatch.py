import pickle, zlib, itertools
S=pickle.load(open('work/samples.pkl','rb')); M=pickle.load(open('work/map.pkl','rb'))
m1=[s[2] for s in S if s[0]==1]
def dec(b):
    r=0
    for j,(c,i,x) in M.items():
        r|=(((b>>j)&1)^x)<<i
    return r
d=bytes(dec(b) for b in m1)
print(d, hex(zlib.crc32(d)), 1085955926==zlib.crc32(d))
open('work/dispatch.bin','wb').write(d)
