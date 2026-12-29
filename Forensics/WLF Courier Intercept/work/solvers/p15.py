import json,base64,zlib,hashlib,struct,re
o=json.load(open('page15.json'))['evidence'][0]['json']
img=base64.b64decode(o['image']);term=bytes.fromhex(o['terminal'])
recs=[]
for m in re.finditer(re.escape(bytes.fromhex('9d5352')),img):
    s=m.start()+3
    try:
        seq=struct.unpack('>H',img[s:s+2])[0];nonce=img[s+2:s+6];par=img[s+6:s+22];ln=img[s+22]
        pay=img[s+23:s+23+ln];dig=img[s+23+ln:s+39+ln];crc=struct.unpack('>I',img[s+39+ln:s+43+ln])[0]
    except Exception: continue
    if len(dig)!=16: continue
    body=img[s:s+23+ln]
    okd=hashlib.sha256(img[s:s+2]+nonce+par+bytes([ln])+pay).digest()[:16]==dig  # try variants below
    okd2=hashlib.sha256(body).digest()[:16]==dig
    okc=zlib.crc32(img[s:s+39+ln])==crc
    recs.append(dict(seq=seq,nonce=nonce,par=par,pay=pay,dig=dig,okd=okd or okd2,okc=okc))
for r in recs: print(r['seq'],r['nonce'].hex(),r['par'].hex()[:8],r['pay'],r['dig'].hex()[:8],r['okd'],r['okc'])
good=[r for r in recs if r['okd'] and r['okc']]
print(len(recs),len(good))
def dfs(cur,chain):
    if cur==term: return [chain]
    out=[]
    for r in good:
        if r['par']==cur and r['seq']==len(chain): out+=dfs(r['dig'],chain+[r])
    return out
res=dfs(bytes(16),[])
print(len(res))
chain=res[0]
ans=''.join(r['pay'].decode() for r in chain);print(ans)
print(hashlib.sha256(ans.encode()).hexdigest()==o['answer_sha256'])
open('ans/15.txt','w').write(ans)
