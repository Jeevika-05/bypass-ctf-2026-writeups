# usage: decrypt_note.py N -> uses ans/(N-1).txt (N=1: token.txt); writes page%02d.json (or .txt)
import json,hmac,hashlib,base64,struct,zlib,sys,csv
rows=list(csv.reader(open('Seraphite_Headcount.csv')))
nb=json.loads([r[2] for r in rows if r[0]=='notebook'][0]);salt=bytes.fromhex(nb['salt'])
meta={json.loads(r[2])['number']:json.loads(r[2]) for r in rows if r[0]=='page'}
bodies={}
for r in rows:
    if r[0]=='body':
        n,i=map(int,r[1].split(':'));bodies.setdefault(n,{})[i]=r[2]
def dec(n,prev):
    body=''.join(bodies[n][i] for i in sorted(bodies[n]))
    key=hashlib.sha256(prev.encode()+salt).digest()
    raw=base64.b64decode(body);ks=b'';c=0
    while len(ks)<len(raw):
        ks+=hmac.new(key,struct.pack('>HI',n,c),hashlib.sha256).digest();c+=1
    pt=zlib.decompress(bytes(a^b for a,b in zip(raw,ks)))
    assert hashlib.sha256(pt).hexdigest()==meta[n]['sha256']
    return pt
if __name__=='__main__':
    n=int(sys.argv[1])
    prev=open('token.txt' if n==1 else 'ans/%d.txt'%(n-1)).read()
    pt=dec(n,prev)
    try:
        o=json.loads(pt);open('page%02d.json'%n,'wb').write(pt)
        print(o['description'])
        for e in o['evidence']: print('EVID',e['name'],len(json.dumps(e)))
    except Exception:
        print('NONJSON',pt)
