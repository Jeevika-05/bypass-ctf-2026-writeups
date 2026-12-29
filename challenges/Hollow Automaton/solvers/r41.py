from lib import *
import zlib,glob
def bus():
    j=load(41,1);P=j['probes'];F=[]
    for o in range(32):
        s,i,p=max((sum((x>>i&1)^p==(y>>o&1) for x,y in P),i,p) for i in range(32) for p in (0,1));F.append((i,p))
    assert len({i for i,_ in F})==32
    out=b''.join(sum(((t>>o&1)^p)<<i for o,(i,p) in enumerate(F)).to_bytes(4,'little') for t in j['target'])
    return chk(j,out.rstrip(b'\0').decode())
def rack():
    c=load(41,2,'rack-card.json');p=c['field'];k=c['degree']+1;w=c['value_columns'];G=defaultdict(list)
    for f in glob.glob('work/rec/41/2/*.bin'):
        d=open(f,'rb').read();G[d[:10]].append((os.path.basename(f)[:-4],d[10],[int.from_bytes(d[11+2*i:13+2*i],'big') for i in range(w)]))
    chunks={};badids=[]
    for tag,L in G.items():
        for bad in itertools.combinations(range(len(L)),2):
            good=[s for i,s in enumerate(L) if i not in bad]
            A=[[pow(x,i,p) for i in range(k)] for _,x,_ in good];B=np.array([v for _,_,v in good])
            X=solve_mod(A[:k],B[:k],p)
            if X is None or ((np.array(A)@X-B)%p).any():continue
            assert X.max()<256;fr=bytes(X.flatten().tolist());n=fr[1]
            assert zlib.crc32(fr[:2+n])==int.from_bytes(fr[2+n:6+n],'big')
            chunks[fr[0]]=fr[2:2+n].decode();badids+=[L[i][0] for i in bad];break
        else:raise SystemExit('nofit')
    assert sorted(chunks)==list(range(len(chunks)))
    return ''.join(chunks[i] for i in sorted(chunks))+'|'+','.join(sorted(badids))
save(41,[bus(),rack()])
