# usage: decrypt_note.py N  -> reads previous answer from ans/(N-1).txt (N=1: token.txt), writes page%02d.json
import json,hmac,hashlib,base64,struct,zlib,sys,os
j=json.load(open('notebook.json'))
salt=bytes.fromhex(j['salt'])
def dec(n,body,prev):
    key=hashlib.sha256(prev.encode()+salt).digest()
    raw=base64.b64decode(body);ks=b'';c=0
    while len(ks)<len(raw):
        ks+=hmac.new(key,struct.pack('>HI',n,c),hashlib.sha256).digest();c+=1
    return zlib.decompress(bytes(a^b for a,b in zip(raw,ks)))
n=int(sys.argv[1])
prev=open('token.txt' if n==1 else 'ans/%d.txt'%(n-1)).read()
if n==1: prev=prev.strip()
p=j['pages'][n-1]
pt=dec(n,p['body'],prev)
assert hashlib.sha256(pt).hexdigest()==p['sha256']
open('page%02d.json'%n,'wb').write(pt)
o=json.loads(pt)
print(o['description'])
for e in o['evidence']: print('EVID',e['name'],len(json.dumps(e)))
