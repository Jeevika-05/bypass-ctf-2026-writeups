from lib import *
import zlib
def tele():
    j=load(12,1,'telegraph.json');P=j['partial_lengths'];miss=sorted(k for k,v in P.items() if v is None)
    s=j['transmitted_bits'];n=len(s);N=j['plaintext_length']
    order=[i for l in range(4) for i in range(l,n,4)]
    def bursts(w):return [(a,l) for l in j['burst_lengths'] for a in range(w[0],w[1]-l+1)]
    B0,B1=[bursts(w) for w in j['burst_windows']];base=int(s,2)
    msk=lambda a,l:((1<<l)-1)<<(n-a-l)
    streams=[]
    for a in B0:
        for b in B1:
            t=format(base^msk(*a)^msk(*b),'0%db'%n);o=[None]*n
            for k,i in enumerate(order):o[i]=t[k]
            streams.append((''.join(o),a,b))
    sols=[]
    for perm in set(itertools.permutations(j['erased_length_multiset'])):
        L=dict(P);L.update(zip(miss,perm));code=0;prev=0;D={}
        kraft=sum(2**-v for v in L.values())
        if kraft>1+1e-9:continue
        for l,c in sorted((l,c) for c,l in L.items()):
            code<<=l-prev;prev=l;D[format(code,'0%db'%l)]=c;code+=1
        for o,a,b in streams:
            out=[];cur=''
            for ch in o:
                cur+=ch
                if cur in D:
                    out.append(D[cur]);cur=''
                    if len(out)>N:break
                elif len(cur)>8:break
            if cur=='' and len(out)==N:
                m=''.join(out)
                if zlib.crc32(m.encode())==j['crc32']:
                    sols.append('%s|%d:%d,%d:%d|%s'%(m,*a,*b,','.join('%s:%d'%(c,L[c]) for c in miss)))
    print(sols);assert len(set(sols))==1;return sols[0]
def trellis():
    c=load(12,2,'capture.json');k=load(12,2,'known-experiments.json')
    par=[bin(i).count('1')&1 for i in range(32)]
    xs=[];ys=[]
    for t in k['training']:
        h=0
        for i,b in enumerate(t['input']):
            x=(h<<1)|int(b);h=x&15;xs.append(x);ys.append(t['output'][3*i:3*i+3])
    ms=[];ps=[]
    for ch in range(3):
        e,m,p=min((sum(par[x&m]^p!=int(y[ch]) for x,y in zip(xs,ys)),m,p) for m in range(1,32) for p in (0,1));print('err',e,len(xs));ms.append(m);ps.append(p)
    out=[''.join(str(par[x&m]^p) for m,p in zip(ms,ps)) for x in range(32)]
    r=c['encoded'];best={0:(0,'')}
    for i in range(len(r)//3):
        new={}
        for h,(co,path) in best.items():
            for b in (0,1):
                x=h<<1|b;cc=co+sum(u!=v for u,v in zip(out[x],r[3*i:3*i+3]));s=x&15
                if s not in new or cc<new[s][0]:new[s]=(cc,path+str(b))
        best=new
    bits=best[0][1][:-c['tail_bits']];d=int(bits,2).to_bytes(len(bits)//8,'big')
    assert zlib.crc32(d[:-4])==int.from_bytes(d[-4:],'big');print('cost',best[0][0])
    return '%s|%s|%s'%(d[:-4].decode(),','.join(map(str,ms)),''.join(map(str,ps)))
save(12,[tele(),trellis()])
