import numpy as np, itertools, zlib, struct
def rd(b):
    w,h=struct.unpack('<ii',b[18:26]); off=struct.unpack('<I',b[10:14])[0]; bpp=struct.unpack('<H',b[28:30])[0]; assert bpp==24
    rs=((w*3+3)//4)*4; a=np.frombuffer(b[off:],dtype=np.uint8)[:rs*abs(h)].reshape(abs(h),rs)[:,:w*3].reshape(abs(h),w,3)
    return a if h<0 else a[::-1]
def solve(files):
    card=files['plate-card.json']; fid=[tuple(c) for c in card['fiducial_bgr']]
    frames={}
    for i in range(4):
        ref=rd(files['plate-%d-reference.bmp'%i]).astype(int); ex=rd(files['plate-%d-exposed.bmp'%i]).astype(int); H,W,_=ref.shape
        pts=[[ (x,y) for y in range(H) for x in range(W) if tuple(ref[y,x])==f] for f in fid]
        print('plate',i,[len(p) for p in pts])
        diff=(ref^ex)&1
        found=[]
        for p0 in pts[0]:
            for p1 in pts[1]:
                u=(p1[0]-p0[0],p1[1]-p0[1])
                if (u[0]!=0)==(u[1]!=0): continue
                d=abs(u[0])+abs(u[1])
                for v in ((-u[1],u[0]),(u[1],-u[0])):
                    p2=(p0[0]+v[0],p0[1]+v[1])
                    if p2 not in pts[2]: continue
                    ok=all(0<=p0[0]+x*u[0]+y*v[0]<W and 0<=p0[1]+x*u[1]+y*v[1]<H for x in range(16) for y in range(16))
                    if not ok: continue
                    for c in range(3):
                        bits=[]
                        for y in range(1,16):
                            for x in range(1,16):
                                px=p0[0]+x*u[0]+y*v[0]; py=p0[1]+x*u[1]+y*v[1]
                                bits.append(int(diff[py,px,(x+2*y+c)%3]))
                        data=bytes(int(''.join(map(str,bits[k*8:k*8+8])),2) for k in range(26))
                        if data[1]==20 and zlib.crc32(data[:22])==int.from_bytes(data[22:],'big'):
                            found.append((data[0],data[2:22])); print(' valid frame',i,p0,u,v,c,data[0],data[2:22])
        frames[i]=found
    allf=[f for l in frames.values() for f in l]
    byidx={}
    for idx,t in allf: byidx.setdefault(idx,set()).add(t)
    for combo in itertools.product(*[sorted(byidx[k]) for k in range(3)]):
        msg=b''.join(combo)
        if zlib.crc32(msg)==card['combined_crc32']: return msg.decode()
    raise Exception('no combo')
