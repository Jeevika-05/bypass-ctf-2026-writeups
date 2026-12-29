import pickle, numpy as np, struct, zlib, binascii
weak,strong=pickle.load(open('keys.pkl','rb'))
pilot=weak[0][0]; m={k:i for i,k in enumerate(pilot)}
blocks=[''.join('%X'%m[k] for k in b[0]) for b in weak[1:]]
for b in blocks: print(len(b), b[:6], b[6:9], b[9:])
pickle.dump(blocks,open('hex.pkl','wb'))

def ham(c):                       # standard Hamming(7,4): p1 p2 d1 p3 d2 d3 d4
    c=c[:]
    s=(c[0]^c[2]^c[4]^c[6]) + 2*(c[1]^c[2]^c[5]^c[6]) + 4*(c[3]^c[4]^c[5]^c[6])
    if s: c[s-1]^=1
    return [c[2],c[4],c[5],c[6]], s
parts={}
for bi,b in enumerate(blocks):
    nbytes=int(b[6:9],16); n=nbytes*2
    bits=[int(x) for h in b[9:] for x in format(int(h,16),'04b')][:n*7]
    data=[]; fixes=0
    for r in range(n):
        d,s=ham([bits[c*n+r] for c in range(7)]); data+=d; fixes+=bool(s)
    pkt=bytes(int(''.join(map(str,data[i:i+8])),2) for i in range(0,len(data),8))
    body,crc=pkt[:-4],struct.unpack('>I',pkt[-4:])[0]
    ok=binascii.crc32(body)==crc
    idx,total,scrc,ln=pkt[2],pkt[3],struct.unpack('>I',pkt[4:8])[0],pkt[8]
    print(bi,fixes,pkt.hex(),ok,idx,total,hex(scrc),ln)
    if ok: parts[idx]=(total,scrc,pkt[9:9+ln])
stream=b''.join(parts[i][2] for i in sorted(parts))
print(sorted(parts),len(stream),hex(binascii.crc32(stream)))
msg=zlib.decompress(stream)
open('dispatch.bin','wb').write(msg); print(msg)
