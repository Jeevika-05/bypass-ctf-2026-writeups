import struct, json, collections
d = open('work/Clockwork_Requiem.cvm','rb').read()
def chunks():
    o = 4
    out = {}
    while o + 8 <= len(d):
        t = d[o:o+4].decode(); n = struct.unpack('>I', d[o+4:o+8])[0]
        out[t] = d[o+8:o+8+n]; o += 8 + n
    return out
C = chunks()
for k,v in C.items():
    open('work/%s.bin'%k,'wb').write(v)
    print(k, len(v))
print(json.dumps(json.loads(C['ARCI']), indent=1))
A, T, P = C['ASMB'], C['TRCE'], C['PROG']
print(A.hex())
print(P[:96].hex())
o = 0; ex = []
while o < len(T):
    n = T[o]; o+=1
    before = T[o:o+80]; o+=80
    ph = [T[o+3*i:o+3*i+3] for i in range(n)]; o+=3*n
    after = T[o:o+80]; o+=80
    ex.append((before, ph, after))
print(len(ex), collections.Counter(len(e[1]) for e in ex))
for b,p,a in ex[:6]:
    diff = [(i,b[i],a[i]) for i in range(80) if b[i]!=a[i]]
    print([x.hex() for x in p], diff)
