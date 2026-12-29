import json,hashlib,zlib
d=json.load(open('work/Ferrite_Cathedral.json'))['archive']
prev=open('dispatch.bin','rb').read()
pt=bytes(x^y for x,y in zip(bytes.fromhex(d['entries'][0]),hashlib.shake_256(b'FC'+(1).to_bytes(4,'big')+prev).digest(len(d['entries'][0])//2)))
j=json.loads(zlib.decompress(pt)); print(json.dumps(j,indent=1)[:5000])
