from lib import *
def shop():
    j=load(38,1,'job-shop.json');J=j['jobs'];best=[10**9,None];seen=defaultdict(list)
    def dfs(idx,jr,mr,seq):
        lb=max(max(jr[k]+sum(d for _,d in J[k][idx[k]:]) for k in range(5)),max(mr[m]+sum(d for k in range(5) for mm,d in J[k][idx[k]:] if mm==m) for m in range(j['machines'])))
        if lb>=best[0]:return
        if len(seq)==15:best[:]=[lb,seq];return
        key=tuple(idx);st=tuple(jr)+tuple(mr)
        if any(all(a<=b for a,b in zip(o,st)) for o in seen[key]):return
        seen[key].append(st)
        for k in range(5):
            if idx[k]<3:
                m,d=J[k][idx[k]];e=max(jr[k],mr[m])+d
                i2=idx[:];i2[k]+=1;a=jr[:];a[k]=e;b=mr[:];b[m]=e;dfs(i2,a,b,seq+[k])
    dfs([0]*5,[0]*5,[0]*3,[]);return '%d|%s'%(best[0],','.join(map(str,best[1])))
def nonc():
    j=load(38,2);p=j['p'];by=defaultdict(list)
    for l,x,y in j['probes']:by[l].append((x,y))
    F={}
    for l,L in by.items():
        best=(0,)
        for i in range(5):
            for k in range(5):
                if i==k:continue
                c=Counter()
                for (x,y),(u,v) in itertools.combinations(L,2):
                    if (x[k]-u[k])%p:
                        a=((y[i]-x[i])-(v[i]-u[i]))*pow(x[k]-u[k],-1,p)%p;b=(y[i]-x[i]-a*x[k])%p
                        if a:c[a,b]+=1
                for (a,b),_ in c.most_common(3):
                    g=sum(all(y[q]==((x[q]+a*x[k]+b)%p if q==i else x[q]) for q in range(5)) for x,y in L)
                    if g>best[0]:best=(g,i,k,a,b)
        F[l]=best[1:];print(l,best[0],len(L))
    t=j.get('terminal');r=list(t)
    for l in j['program'][::-1]:i,k,a,b=F[l];r[i]=(r[i]-a*r[k]-b)%p
    return chk(j,','.join(map(str,r)))
save(38,[shop(),nonc()])
