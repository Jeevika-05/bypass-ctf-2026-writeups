import json,hashlib,struct,zlib,sys
d=json.load(open('stage2_samples.json'))
ctl=json.loads(open('Saint_Marys_Circuit_full.vcd').read().split('\n')[10][len('$comment CONTROL '):-len(' $end')])
arc=b''.join(w.to_bytes(32,'big') for w in d['m2'])[:ctl['archive_bytes']]
recs=[];p=0
while p<len(arc):
    n=struct.unpack('>I',arc[p:p+4])[0];recs.append(arc[p+4:p+4+n]);p+=4+n
print(len(recs),p==len(arc),[len(r) for r in recs][:5])
open('archive.bin','wb').write(arc)
def dec(n,prev,ct):
    ks=hashlib.shake_256(b'QC'+struct.pack('>I',n)+prev.encode()).digest(len(ct))
    return zlib.decompress(bytes(a^b for a,b in zip(ct,ks)))
if __name__=='__main__':
    prev=open('dispatch.txt').read()
    pt=dec(1,prev,recs[0]);print(pt[:200]);open('rec01.bin','wb').write(pt)
