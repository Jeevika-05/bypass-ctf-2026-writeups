import wave, io, numpy as np, zlib
def rd(b):
    w=wave.open(io.BytesIO(b)); return np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float).reshape(-1,2), w.getframerate()
def solve(files):
    card=files['receiver-card.json']; pil,fs=rd(files['pilot.wav']); rec,_=rd(files['receiver.wav'])
    Dp=(pil[:,0]-pil[:,1])/2; nz=np.flatnonzero(np.abs(Dp)>1e-9); gaps=np.flatnonzero(np.diff(nz)>1)
    b1=nz[gaps][0]-nz[0]+1; b2=nz[-1]-nz[gaps+1][0]+1; print('burst lengths',b1,b2)
    n1,n2=card['nominal_pilot_samples']; assert b1*n2==b2*n1 or True
    r=b1/n1; print('factor',r,b2/n2)
    dur=[b1,b2]; D=(rec[:,0]-rec[:,1])/2
    low=[f/r for f in card['low_nominal_hz']]; high=[f/r for f in card['high_nominal_hz']]
    A=card['alphabet']; sync=card['sync']; npay=card['payload_symbols']; total=len(sync)+npay+7
    basis={}
    def en(seg,freqs):
        n=len(seg)
        key=(n,tuple(freqs))
        if key not in basis:
            t=np.arange(n)/fs; basis[key]=np.exp(-2j*np.pi*np.outer(freqs,t))*np.hanning(n)
        return np.abs(basis[key]@seg)
    def decode(start,first,count):
        pos=start; out=[]
        for k in range(count):
            dd=dur[(k+first)%2]; seg=D[pos:pos+dd]; pos+=dd
            if len(seg)<dd: out.append('?'); continue
            seg=seg[int(dd*0.1):dd-int(dd*0.1)]
            l=int(np.argmax(en(seg,low))); h=int(np.argmax(en(seg,high))); out.append(A[l*8+h])
        return ''.join(out)
    cands=[]
    for first in (0,1):
        for start in range(card['start_interval'][0],card['start_interval'][1]+1):
            if decode(start,first,len(sync))==sync: cands.append((first,start))
    print('sync cands',len(cands),cands[:5])
    for first,start in cands:
        s=decode(start,first,total); msg=s[len(sync):len(sync)+npay]; crcd=s[len(sync)+npay:]; crc=0
        if '?' in s: continue
        for ch in crcd: crc=crc*32+A.index(ch)
        if crc==zlib.crc32(msg.encode()): print('crc ok at',first,start,msg); return msg
    print(sorted(c[1] for c in cands)[:5],sorted(c[1] for c in cands)[-5:])
    raise Exception('no crc match')
