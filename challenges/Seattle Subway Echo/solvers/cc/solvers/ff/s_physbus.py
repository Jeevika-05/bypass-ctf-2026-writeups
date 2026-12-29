import itertools, hashlib
from collections import Counter
NAMES=['XOR3','ADDSUB','ROL','SWAP']
def fwd(r,op,a,b,c):
    if op=='XOR3': r[a]^=r[b]^r[c]
    elif op=='ADDSUB': r[a]=(r[a]+r[b]-r[c])&255
    elif op=='ROL': s=r[b]&7; r[a]=((r[a]<<s)|(r[a]>>(8-s)))&255
    elif op=='SWAP': r[a],r[b]=r[b],r[a]
def inv(r,op,a,b,c):
    if op=='XOR3': r[a]^=r[b]^r[c]
    elif op=='ADDSUB': r[a]=(r[a]-r[b]+r[c])&255
    elif op=='ROL': s=r[b]&7; r[a]=((r[a]>>s)|(r[a]<<(8-s)))&255
    elif op=='SWAP': r[a],r[b]=r[b],r[a]
def solve(d):
    rows=d['assembly']; perm=[];masks=[]
    for k in range(4):
        best=None
        for f in range(4):
            c=Counter(p[k]^l[f] for l,p in rows); m,cnt=c.most_common(1)[0]
            if best is None or cnt>best[0]: best=(cnt,f,m)
        perm.append(best[1]); masks.append(best[2]); print('slot',k,'field',best[1],'mask',best[2],'votes',best[0],'/',len(rows))
    def unp(p):
        L=[0]*4
        for k in range(4): L[perm[k]]=p[k]^masks[k]
        return L
    prog=[unp(p) for p in d['program']]
    tr=[(i,[unp(p) for p in ins],f) for i,ins,f in d['traces']]
    ops=sorted({x[0] for x in prog}|{x[0] for _,ins,_ in tr for x in ins}); print('opcodes',ops); assert len(ops)==4
    good=[]
    for order in itertools.permutations(NAMES):
        mp=dict(zip(ops,order)); ok=True
        for i,ins,f in tr:
            r=list(i)
            for o,a,b,c in ins: fwd(r,mp[o],a,b,c)
            if r!=f: ok=False;break
        if ok: good.append(mp)
    print('maps',good); mp=good[0]
    r=list(d['terminal'])
    for o,a,b,c in reversed(prog): inv(r,mp[o],a,b,c)
    f=list(r)
    for o,a,b,c in prog: fwd(f,mp[o],a,b,c)
    assert f==d['terminal']
    ans=bytes(r).hex(); print('sha ok',hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256'])
    return ans
