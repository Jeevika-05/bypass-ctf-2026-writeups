import json,zlib
# ---- part 1: sheared codebook
d=json.loads(open('rec05_1.json','rb').read())
cap=[e['json'] for e in d if e['name']=='capture.json'][0];cal=[e['json'] for e in d if e['name']=='codebook-calibration.json'][0]
def canon(n):
    d1,d2,d3,d4=(n>>3)&1,(n>>2)&1,(n>>1)&1,n&1
    p1=d1^d2^d4;p2=d1^d3^d4;p4=d2^d3^d4
    return [p1,p2,d1,p4,d2,d3,d4]  # positions 1..7
perm=[];pol=[]
for k in range(7):
    best=None
    for i in range(7):
        for c in (0,1):
            m=sum((canon(n)[i]^c)!=obs[k] for n,obs in cal['training'])
            if best is None or m<best[0]: best=(m,i,c)
    print(k,best);perm.append(best[1]);pol.append(best[2])
assert sorted(perm)==list(range(7))
tagmap={t['tag']:t['actual_plane'] for t in cal['plane_tags']}
W=cap['word_count'];bits=cap['bits'];assert len(bits)==7*W
seg={}
for idx,tag in enumerate(cap['planes']): seg[tagmap[tag]]=bits[idx*W:(idx+1)*W]
nib=[]
for m in range(W):
    obs=[int(seg[k][m]) for k in range(7)]
    cw=[0]*7
    for k in range(7): cw[perm[k]]=obs[k]^pol[k]
    syn=0
    for p in (1,2,4):
        par=0
        for pos in range(1,8):
            if pos&p: par^=cw[pos-1]
        if par: syn|=p
    if syn: cw[syn-1]^=1
    nib.append(cw[2]<<3|cw[4]<<2|cw[5]<<1|cw[6])
for order in (0,1):
    bs=bytes((nib[i]<<4|nib[i+1]) if order==0 else (nib[i+1]<<4|nib[i]) for i in range(0,W,2))
    msg,crc=bs[:-4],int.from_bytes(bs[-4:],'big')
    if zlib.crc32(msg)==crc: print(order,msg);a1='%s|%s|%s'%(msg.decode(),','.join(map(str,perm)),''.join(map(str,pol)));break
print(a1)
# ---- part 2: latent channel (Viterbi, lexicographically smallest)
d=json.loads(open('rec05_2.json','rb').read())[0]['json']
T=d['transition_cost'];E=d['emission_cost'];S=d['states'];obs=d['observations'];n=len(obs);K=len(S);INF=10**9
suf=[[INF]*K for _ in range(n+1)]
for j in range(K): suf[n][j]=0 if j==d['terminal'] else INF
for i in range(n-1,-1,-1):
    for p in range(K): suf[i][p]=min(T[p][j]+E[j][obs[i]]+suf[i+1][j] for j in range(K))
path=[];p=d['start']
for i in range(n):
    for j in range(K):
        if T[p][j]+E[j][obs[i]]+suf[i+1][j]==suf[i][p]: path.append(j);p=j;break
a2='%d|%s'%(suf[0][d['start']],''.join(S[j] for j in path));print(a2[:80])
open('ans/5.txt','w').write(a1+'\n'+a2)
