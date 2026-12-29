from lib import *
import zlib,glob,struct
def lifts():
    j=load(25,1);c=[int(v) for v in j['terminal']]
    for i,k,m in reversed(j['operations']):assert i!=k;c[i]-=m*c[k]**2
    return chk(j,','.join(map(str,c)))
def arch():
    card=load(25,2,'directory-card.json');B=[]
    for f in glob.glob('work/rec/25/2/*.bin'):
        d=open(f,'rb').read()
        for rev in 'AB':
            if rev=='A':par,o,n,crc=struct.unpack('<BBHI',d[:8])
            else:crc,o,par,n=struct.unpack('>IBBH',d[:8])
            body=d[8:8+n]
            if len(body)!=n or n%2:continue
            body=bytes(v^((par^(o*29))&255) for v in body);out=bytearray();ok=True
            for a,b in zip(body[::2],body[1::2]):
                cnt,val=(a,b) if rev=='A' else (b,a)
                if not cnt:ok=False;break
                out+=bytes([val])*cnt
            if not ok:continue
            p=0;pl=bytearray()
            for v in out:p^=v;pl.append(p)
            if zlib.crc32(pl)==crc:B.append((o,par,crc,bytes(pl)))
    B=list(set(B));print('valid',len(B))
    def dfs(i,prev,acc):
        if i==card['blocks']:
            s=b''.join(acc)
            return s if prev==card['terminal_crc32'] and hashlib.sha256(s).hexdigest()==card['archive_sha256'] else None
        for o,par,crc,pl in B:
            if o==i%8 and par==prev&255:
                r=dfs(i+1,crc,acc+[pl])
                if r:return r
    return dfs(0,0,[]).decode()
save(25,[lifts(),arch()])
