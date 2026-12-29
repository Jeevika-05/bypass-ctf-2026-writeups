import os, sys, numpy as np
sys.setrecursionlimit(10000)
def readppm(b):
    parts=b.split(b'\n',3); w,h=map(int,parts[1].split()); return np.frombuffer(parts[3],dtype=np.uint8)[:w*h*3].reshape(h,w,3).astype(int)
def edges(img):
    # clockwise edges, non-corner pixels
    top=img[0,1:-1]; right=img[1:-1,-1]; bottom=img[-1,-2:0:-1]; left=img[-2:0:-1,0]
    return [top,right,bottom,left]
def solve(files):
    card=files['mural-card.json']; n=card['size']; thr=card['threshold']; anchor=card['anchor']
    tiles={k.split('/')[-1][:-4]:readppm(v) for k,v in files.items() if k.startswith('tiles/')}
    ids=sorted(tiles); assert len(ids)==n*n
    # E[id][k] = 4 edges after k clockwise quarter turns
    E={}
    for t in ids:
        E[t]=[edges(np.rot90(tiles[t],-k)) for k in range(4)]
    dark=lambda e: (e<=6).all()
    D={t:[[bool(dark(e)) for e in E[t][k]] for k in range(4)] for t in ids}
    def dist(e1,e2): return int(np.abs(e1-e2[::-1]).sum())
    grid=[[None]*n for _ in range(n)]; used=set(); sols=[]
    def rec(pos):
        if len(sols)>1: return
        if pos==n*n: sols.append([row[:] for row in grid]); return
        r,c=divmod(pos,n)
        for t in ([anchor] if pos==0 else ids):
            if t in used: continue
            for k in range(4):
                dk=D[t][k]
                if dk[0]!=(r==0) or dk[3]!=(c==0) or dk[1]!=(c==n-1) or dk[2]!=(r==n-1): continue
                if c>0:
                    lt,lk=grid[r][c-1]
                    if dist(E[lt][lk][1],E[t][k][3])>thr: continue
                if r>0:
                    ut,uk=grid[r-1][c]
                    if dist(E[ut][uk][2],E[t][k][0])>thr: continue
                grid[r][c]=(t,k); used.add(t); rec(pos+1); used.discard(t); grid[r][c]=None
    rec(0)
    print('solutions',len(sols)); assert len(sols)==1
    return ','.join('%s:%d'%(t,k) for row in sols[0] for t,k in row)
