from lib import *
import zlib
def vault():
    L=load(47,1,'left-register.json')['records'];R=load(47,1,'right-register.json');C=R['calibration'];T=[]
    for i in range(5):
        n,k,s,o=max((c,k,s,o) for k in range(5) for s in (1,-1) for o,c in [Counter(b[i]-s*a[k] for a,b in C).most_common(1)[0]]);T.append((k,s,o));print(n,len(C))
    assert sorted(t[0] for t in T)==list(range(5))
    out=[]
    for l in L:
        v=[s*l['signature'][k]+o for k,s,o in T];m=[r['id'] for r in R['records'] if sum(a==b for a,b in zip(v,r['signature']))>=4];assert len(m)==1,m;out.append((l['id'],m[0]))
    return ','.join('%s:%s'%x for x in sorted(out))
def prism():
    j=load(47,2,'calibration.json');c=load(47,2,'capture.json');p=j['modulus'];A=c['alphabet']
    lp=[max(range(6),key=lambda k:sum(x['exported'][i]==x['canonical'][k] for x in j['channel_labels'])) for i in range(6)];assert sorted(lp)==list(range(6))
    def can(e):
        v=[0]*6
        for i,k in enumerate(lp):v[k]=e[i]
        return v
    S=j['samples'];X=[s['stimulus']+[1] for s in S];Y=[can(s['exported']) for s in S]
    W=[[int(v) for v in ransac(X,[y[i] for y in Y],p,len(S)-9)] for i in range(6)]
    bad=sorted(s['id'] for s,x,y in zip(S,X,Y) if any((sum(a*b for a,b in zip(W[i],x))-y[i])%p for i in range(6)));print('bad',len(bad))
    M=[w[:6] for w in W];prev=c['initial_feedback'];out=''
    for blk in c['blocks']:
        y=can(blk);u=solve_mod(M,[(y[i]-W[i][6])%p for i in range(6)],p)[:,0]
        out+=''.join(A[(int(u[i])-prev[i])%p] for i in range(6));prev=y
    for n in range(len(out),0,-1):
        if zlib.crc32(out[:n].encode())==c['crc32']:return out[:n]+'|'+','.join(bad)
    raise SystemExit('crc '+out)
save(47,[vault(),prism()])
