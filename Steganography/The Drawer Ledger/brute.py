import pickle,itertools,sys
tiles,members=pickle.load(open('tiles.pkl','rb'))
n=288
import numpy as np
def score(b):
    if not b: return 0
    pr=sum(1 for c in b[:4000] if 32<=c<127 or c in (9,10,13))/len(b[:4000])
    return pr
def stream(order_key,skip_title=True,tile_order='raster'):
    out=[]
    cells=[(y,x) for y in range(n) for x in range(n)] if tile_order=='raster' else [(y,x) for x in range(n) for y in range(n)]
    for y,x in cells:
        if skip_title and y<30: continue
        d=tiles[y][x]
        for g in sorted(d,key=order_key): out.append(d[g])
    return out
def pack(sym,msb=True):
    bs=bytearray()
    for i in range(0,len(sym)-3,4):
        a,b,c,d=sym[i:i+4]
        bs.append((a<<6|b<<4|c<<2|d) if msb else (d<<6|c<<4|b<<2|a))
    return bytes(bs)
keys={'gid':lambda g:g,'gid_rev':lambda g:-g}
for kn,k in keys.items():
  for to in ('raster','col'):
    for st in (True,):
        s=stream(k,st,to)
        for perm in itertools.permutations(range(4)):
            m=[perm[v] for v in s]
            for msb in (True,False):
                b=pack(m,msb)
                sc=score(b)
                if sc>0.5 or b'BYPASS' in b or b[:4] in (b'\x89PNG',b'PK\x03\x04',b'%PDF',b'\x1f\x8b\x08') :
                    print(kn,to,perm,msb,sc,b[:60])
print('done')
