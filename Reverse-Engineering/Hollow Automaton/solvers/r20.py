from lib import *
import zlib,glob,struct
def lang():
    j=load(20,2,'parallel-corpus.json');pos={'past':('O','V','S'),'present':('S','O','V'),'future':('V','S','O')}
    N=defaultdict(Counter);V=defaultdict(Counter);bad=0;suf={'past':'ak','present':'um','future':'es'}
    for e in j['examples']:
        w=e['utterance'].split();g=e['gloss'];t=g[5]
        for wd,role in zip(w,pos[t]):
            if role=='V':
                if not wd.endswith(suf[t]):bad+=1
                if g[2]!='?':V[wd[:-2]][g[2]]+=1
            else:
                if wd[:2]!={'S':'qu','O':'za'}[role]:bad+=1
                n,num=(g[0],g[1]) if role=='S' else (g[3],g[4])
                if n!='?' and num!='?':N[wd[2:]][n,num]+=1
    print('violations',bad,'ambiguous',[k for k,c in list(N.items())+list(V.items()) if len(c)>1][:5])
    out=[]
    for q in j['queries']:
        r={}
        for wd in q.split():
            if wd[-2:] in ('ak','um','es'):r['V']=V[wd[:-2]].most_common(1)[0][0];r['t']={v:k for k,v in suf.items()}[wd[-2:]]
            else:r[{'qu':'S','za':'O'}[wd[:2]]]=N[wd[2:]].most_common(1)[0][0]
        out.append('-'.join([*r['S'],r['V'],*r['O'],r['t']]).lower())
    return '|'.join(out)
def plates():
    card=load(20,1,'plate-card.json');cols=[np.array(c) for c in card['fiducial_bgr']];frames=[]
    def bmp(f):
        d=open('work/rec/20/1/'+f,'rb').read();off=struct.unpack('<I',d[10:14])[0];w,h=struct.unpack('<ii',d[18:26]);H=abs(h)
        a=np.frombuffer(d[off:off+w*H*3],np.uint8).reshape(H,w,3);return a if h<0 else a[::-1]
    for i in range(4):
        R=bmp('plate-%d-reference.bmp'%i).astype(int);X=bmp('plate-%d-exposed.bmp'%i).astype(int);H,W,_=R.shape
        P=[[(int(x),int(y)) for y,x in zip(*np.nonzero((R==c).all(2)))] for c in cols]
        for o in P[0]:
            for a in P[1]:
                for b in P[2]:
                    u=(a[0]-o[0],a[1]-o[1]);v=(b[0]-o[0],b[1]-o[1])
                    if not((u[0]==0)!=(u[1]==0) and u[0]*v[0]+u[1]*v[1]==0 and abs(sum(u))==abs(sum(v))):continue
                    for c in range(3):
                        bits='';
                        for y in range(1,16):
                            for x in range(1,16):
                                px=o[0]+x*u[0]+y*v[0];py=o[1]+x*u[1]+y*v[1]
                                if not(0<=px<W and 0<=py<H):break
                                ch=(x+2*y+c)%3;bits+=str((int(R[py,px,ch])^int(X[py,px,ch]))&1)
                        if len(bits)<208:continue
                        fr=int(bits[:208],2).to_bytes(26,'big')
                        if zlib.crc32(fr[:22])==int.from_bytes(fr[22:],'big'):frames.append((fr[0],fr[2:22]));print(i,fr)
    g=defaultdict(set)
    for k,m in frames:g[k].add(m)
    sols=[b''.join(s) for s in itertools.product(*(g[k] for k in range(3))) if zlib.crc32(b''.join(s))==card['combined_crc32']]
    assert len(sols)==1;return sols[0].decode()
save(20,[plates(),lang()])
