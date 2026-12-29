import zlib
def par(v): return bin(v).count('1')&1
def enc(bits,masks,pol):
    h=0; out=[]
    for b in bits:
        x=(h<<1)|b
        for m,p in zip(masks,pol): out.append(par(x&m)^p)
        h=x&15
    return out
def solve(files):
    cap=files['capture.json']; kn=files['known-experiments.json']; nch=kn['output_channels']
    masks=[];pol=[]
    for c in range(nch):
        best=None
        for m in range(1,32):
            for p in (0,1):
                err=0
                for t in kn['training']:
                    h=0
                    for i,ch in enumerate(t['input']):
                        x=(h<<1)|int(ch); err+= (par(x&m)^p)!=int(t['output'][i*nch+c]); h=x&15
                if best is None or err<best[0]: best=(err,m,p)
        print('channel',c,best); masks.append(best[1]); pol.append(best[2])
    r=[int(ch) for ch in cap['encoded']]; n=len(r)//nch; INF=10**9
    cost=[0]+[INF]*15; back=[]
    for i in range(n):
        new=[INF]*16; bk=[None]*16
        for h in range(16):
            if cost[h]>=INF: continue
            for b in (0,1):
                x=(h<<1)|b; nh=x&15; d=sum((par(x&m)^p)!=r[i*nch+k] for k,(m,p) in enumerate(zip(masks,pol)))
                if cost[h]+d<new[nh]: new[nh]=cost[h]+d; bk[nh]=(h,b)
        cost=new; back.append(bk)
    s=0; bits=[]
    for i in range(n-1,-1,-1): h,b=back[i][s]; bits.append(b); s=h
    bits=bits[::-1]; print('path cost',cost[0]); bits=bits[:-cap['tail_bits']]
    data=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,len(bits),8))
    msg,crc=data[:-4],int.from_bytes(data[-4:],'big'); print(msg,zlib.crc32(msg)==crc)
    return msg.decode()+'|'+','.join(map(str,masks))+'|'+''.join(map(str,pol))
