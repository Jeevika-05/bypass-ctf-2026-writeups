import json,zlib,hashlib,struct
from collections import defaultdict
o=json.load(open('page16.json'))['evidence'][0]['json']
term=bytes.fromhex(o['terminal'])
frag=defaultdict(lambda: defaultdict(set))
for h in o['pages']:
    b=bytes.fromhex(h)
    fid,idx,cnt=b[:4],b[4],b[5]
    for cl in (4,):
        body,crc=b[6:-4],struct.unpack('<I',b[-4:])[0]
        if zlib.crc32(b[:-4])==crc: frag[fid][idx].add(body)
        else: print('badcrc',h)
frames=[]
for fid,d in frag.items():
    print(fid.hex(),{i:[x.hex() for x in v] for i,v in sorted(d.items())})
    if sorted(d)!=list(range(5)) or any(len(v)!=1 for v in d.values()): print('  incomplete/ambig');continue
    fr=b''.join(next(iter(d[i])) for i in range(5))
    seq=struct.unpack('<H',fr[:2])[0];par=fr[2:14];pay=fr[14:22];dig=fr[22:34];crc=struct.unpack('<I',fr[34:38])[0]
    okd=hashlib.blake2s(fr[:22],digest_size=12).digest()==dig
    okc=zlib.crc32(fr[:34])==crc
    print(' ',len(fr),seq,par.hex(),pay,dig.hex(),okd,okc)
    frames.append((seq,par,pay,dig,okd,okc))
good=[f for f in frames if f[4] and f[5]]
def dfs(cur,chain):
    if cur==term: return [chain]
    out=[]
    for f in good:
        if f[1]==cur and f[0]==len(chain): out+=dfs(f[3],chain+[f])
    return out
res=dfs(bytes(12),[]);print(len(res))
ans=''.join(f[2].decode() for f in res[0]);print(ans)
print(hashlib.sha256(ans.encode()).hexdigest()==o['answer_sha256'])
open('ans/16.txt','w').write(ans)
