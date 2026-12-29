from lib import *
def col():
    j=load(31,1);B=[(x[i:i+7],y[i:i+7]) for x,y in j['probes'] for i in range(0,len(x),7)]
    def merge(M,i,k):
        f,g=dict(M[0]),dict(M[1])
        for x,y in B:
            a,b=x[k],y[i]
            if f.setdefault(a,b)!=b or g.setdefault(b,a)!=a:return None
        return f,g
    def dfs(i,used,M,perm):
        if i==7:yield perm,M;return
        for k in range(7):
            if k in used:continue
            m=merge(M,i,k)
            if m:yield from dfs(i+1,used|{k},m,perm+[k])
    t=j['target']
    for perm,(f,g) in dfs(0,set(),({},{}),[]):
        out=''
        for b in range(0,len(t),7):
            w=['']*7
            for i,k in enumerate(perm):w[k]=g.get(t[b+i],'?')
            out+=''.join(w)
        if sha(out[:j['length']])==j['answer_sha256']:return out[:j['length']]
def pred():
    j=load(31,2);prog=json.loads(j['program']) if isinstance(j['program'],str) else j['program'];T=json.loads(j['terminal']) if isinstance(j['terminal'],str) else j['terminal']
    ops=sorted({p[0] for p in prog}|{p[0] for _,pr,_ in j['probes'] for p in pr})
    def step(c,o,a,b,d,m,sg):
        if c[b]%m[o]<c[d]%m[o]:c[a]=(c[a]+sg*c[b])&255
        else:c[a]^=c[d]
    def run(c,pr,m,sg=1):
        c=list(c)
        for q in pr:step(c,*q,m,sg)
        return c
    fits=[dict(zip(ops,q)) for q in itertools.permutations((3,5,7,11)) ]
    fits=[m for m in fits if all(run(s,pr,m)==e for s,pr,e in j['probes'])];assert len(fits)==1
    return chk(j,bytes(run(T,prog[::-1],fits[0],-1)).hex())
a=col();assert a;save(31,[a,pred()])
