import numpy as np, zlib
def runs(x):
    r=[];c=1
    for i in range(1,len(x)):
        if (x[i]>0)==(x[i-1]>0): c+=1
        else: r.append(c); c=1
    r.append(c); return r
def solve(files):
    rc=files['receiver.json']; cap=np.frombuffer(files['capture.i16'],dtype='<i2').astype(float); pil=np.frombuffer(files['pilot.i16'],dtype='<i2').astype(float)
    rl=runs(pil); print('pilot runs',rl[:40])
    # determine base and period: base = min run, extra at chip k where run==base+1
    base=min(rl); ex=[k+1 for k,r in enumerate(rl) if r>base]; print('base',base,'extra chips',ex[:6])
    per=ex[0]; assert all(e%per==0 for e in ex), ex
    codes=[np.array(c,float) for c in rc['chip_candidates']]; sync=[int(b) for b in rc['sync']]
    nbits=16+36*2*7; nch=nbits*31
    def S(k): return base*k+k//per
    bnd=np.array([S(k) for k in range(nch+1)])
    cs=np.concatenate([[0],np.cumsum(cap)])
    results=[]
    for start in range(rc['start_interval'][0],rc['start_interval'][1]+1):
        if start+bnd[16*31]>len(cap): continue
        # chip means for sync chips
        idx=start+bnd[:16*31+1]
        chip=(cs[idx[1:]]-cs[idx[:-1]])/(idx[1:]-idx[:-1])
        for ci,code in enumerate(codes):
            corr=np.array([chip[i*31:(i+1)*31]@code for i in range(16)])
            sg=np.array([2*b-1 for b in sync])
            score=(corr*sg).sum()
            results.append((abs(score),np.sign(score),start,ci))
    results.sort(reverse=True); print(results[:6])
    def decode(start,ci,pol):
        idx=start+bnd; ok=idx[-1]<=len(cap)
        chip=(cs[idx[1:]]-cs[idx[:-1]])/(idx[1:]-idx[:-1])
        bits=[1 if pol*(chip[i*31:(i+1)*31]@codes[ci])>0 else 0 for i in range(nbits)]
        assert bits[:16]==sync, 'sync mismatch %s'%bits[:16]
        pay=bits[16:]; nw=72
        nib=[]
        for w in range(nw):
            b=[0]+[pay[pos*nw+w] for pos in range(7)]
            syn=0
            for k in range(1,8):
                if b[k]: syn^=k
            if syn: b[syn]^=1
            nib.append((b[3]<<3)|(b[5]<<2)|(b[6]<<1)|b[7])
        return bytes((nib[i]<<4)|nib[i+1] for i in range(0,nw,2))
    seen=[]
    for sc,pol,start,ci in results[:40]:
        try: data=decode(start,ci,int(pol))
        except AssertionError as e: continue
        msg,crc=data[:32],int.from_bytes(data[32:],'big')
        print(start,ci,pol,msg,zlib.crc32(msg)==crc)
        if zlib.crc32(msg)==crc: return msg.decode()
    raise Exception('no genuine frame')
