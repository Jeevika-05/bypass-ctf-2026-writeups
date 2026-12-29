import json,base64,hmac,hashlib,zlib,struct,os,sys
n=json.load(open('work/notes4.json'))
salt=bytes.fromhex(n['salt'])
os.makedirs('work/rec',exist_ok=True); os.makedirs('work/ans',exist_ok=True)
prev=open('work/token.txt').read()
for p in n['pages']:
    i=p['number']
    key=hashlib.sha256(prev.encode()+salt).digest()
    c=base64.b64decode(p['body']); ks=b''; k=0
    while len(ks)<len(c):
        ks+=hmac.new(key,struct.pack('>HI',i,k),hashlib.sha256).digest(); k+=1
    try: pt=zlib.decompress(bytes(a^b for a,b in zip(c,ks)))
    except Exception as e: print('record',i,'locked:',e); break
    print('record',i,len(pt),'sha ok',hashlib.sha256(pt).hexdigest()==p['sha256'])
    open('work/rec/%d.txt'%i,'wb').write(pt)
    f='work/ans/%d.txt'%i
    if not os.path.exists(f): break
    prev=open(f,newline='').read()
