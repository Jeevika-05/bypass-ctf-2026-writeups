from lib import *
import zlib
def ham():
    c=load(34,1,'capture.json');k=load(34,1,'codebook-calibration.json')
    def enc(n):
        d=[(n>>s)&1 for s in (3,2,1,0)];w=[0]*7;w[2],w[4],w[5],w[6]=d
        w[0]=d[0]^d[1]^d[3];w[1]=d[0]^d[2]^d[3];w[3]=d[1]^d[2]^d[3];return w
    T=k['training'];perm=[];pol=[]
    for o in range(7):
        s,i,p=max((sum(enc(n)[i]^p==b[o] for n,b in T),i,p) for i in range(7) for p in (0,1));perm.append(i);pol.append(p)
    assert sorted(perm)==list(range(7))
    tg={t['tag']:t['actual_plane'] for t in k['plane_tags']};W=c['word_count'];E=[[0]*7 for _ in range(W)]
    for n,t in enumerate(c['planes']):
        for w in range(W):E[w][tg[t]]=int(c['bits'][n*W+w])
    nib=[]
    for e in E:
        cw=[0]*7
        for o in range(7):cw[perm[o]]=e[o]^pol[o]
        s=0
        for i,b in enumerate(cw,1):
            if b:s^=i
        if s:cw[s-1]^=1
        nib.append(cw[2]*8+cw[4]*4+cw[5]*2+cw[6])
    d=bytes(nib[i]<<4|nib[i+1] for i in range(0,W,2));assert zlib.crc32(d[:-4])==int.from_bytes(d[-4:],'big')
    return '%s|%s|%s'%(d[:-4].decode(),','.join(map(str,perm)),''.join(map(str,pol)))
def part():
    j=load(34,2,'partition.json');n=j['vertices'];L=np.array([(0,)+c for c in itertools.combinations(range(1,n),j['left_size']-1)])
    S=np.zeros((len(L),n),bool);S[np.arange(len(L))[:,None],L]=True;ok=np.ones(len(L),bool)
    for q in j['quotas']:ok&=S[:,q['vertices']].sum(1)==q['left_count']
    cost=sum(w*(S[:,a]^S[:,b]).astype(np.int32) for a,b,w in j['edges']);cost=np.where(ok,cost,10**9);i=int(cost.argmin())
    return '%d|%s'%(cost[i],','.join(map(str,L[i])))
save(34,[ham(),part()])
