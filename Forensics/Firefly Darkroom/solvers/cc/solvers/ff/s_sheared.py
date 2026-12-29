import itertools, zlib
def encode(n):
    d=[(n>>3)&1,(n>>2)&1,(n>>1)&1,n&1]
    b=[0]*8; b[3],b[5],b[6],b[7]=d
    b[1]=b[3]^b[5]^b[7]; b[2]=b[3]^b[6]^b[7]; b[4]=b[5]^b[6]^b[7]
    return [b[k] for k in range(1,8)]   # canonical idx k-1
def decode(cw):
    b=[0]+list(cw); syn=0
    for k in range(1,8):
        if b[k]: syn^=k
    if syn: b[syn]^=1
    return (b[3]<<3)|(b[5]<<2)|(b[6]<<1)|b[7]
def solve(files):
    cap=files['capture.json']; cal=files['codebook-calibration.json']; tr=cal['training']
    cw_=[encode(n) for n,_ in tr]
    cost=[[None]*7 for _ in range(7)]
    for j in range(7):
        for c in range(7):
            m=sum(obs[j]!=cw[c] for cw,(n,obs) in zip(cw_,tr))
            cost[j][c]=min((m,0),(len(tr)-m,1))
    best=sorted((sum(cost[j][p[j]][0] for j in range(7)),p) for p in itertools.permutations(range(7)))
    print(best[:3],len(tr)); assert best[1][0]>best[0][0]+10
    perm=best[0][1]; pol=sum(cost[j][perm[j]][1]<<j for j in range(7))
    polb=[(pol>>j)&1 for j in range(7)]
    nw=cap['word_count']; bits=cap['bits']; tag2act={x['tag']:x['actual_plane'] for x in cal['plane_tags']}
    obs=[[0]*7 for _ in range(nw)]
    for k,tag in enumerate(cap['planes']):
        j=tag2act[tag]; pl=bits[k*nw:(k+1)*nw]
        for w in range(nw): obs[w][j]=int(pl[w])
    nib=[]
    for o in obs:
        cw=[0]*7
        for j in range(7): cw[perm[j]]=o[j]^polb[j]
        nib.append(decode(cw))
    data=bytes((nib[i]<<4)|nib[i+1] for i in range(0,len(nib),2))
    msg,crc=data[:-4],int.from_bytes(data[-4:],'big'); print(msg, zlib.crc32(msg)==crc)
    return msg.decode()+'|'+','.join(map(str,perm))+'|'+''.join(map(str,polb))
