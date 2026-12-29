from lib import *
def parse():
    j=load(28,1,'parse.json');T=j['terminals'];n=len(T);S=j['symbols'];B={}
    for i,t in enumerate(T):
        for s in S:
            c=j['leaf_costs'][s][t]
            if c is not None:B[i,i+1,s]=(c,'%s(%d)'%(s,t))
    for L in range(2,n+1):
        for i in range(n-L+1):
            for k in range(i+1,i+L):
                for par,l,r,c in j['rules']:
                    a=B.get((i,k,l));b=B.get((k,i+L,r))
                    if a and b:
                        v=(a[0]+b[0]+c,'%s(%s,%s)'%(par,a[1],b[1]))
                        if (i,i+L,par) not in B or v<B[i,i+L,par]:B[i,i+L,par]=v
    return '%d|%s'%B[0,n,j['root']]
def mesh():
    j=load(28,2,'phase-mesh.json');p=j['modulus'];N=j['nodes'];an,av=j['anchor'];G=defaultdict(list)
    for r in j['readings']:G[r['b']].append((r['a'],r['delta']));G[r['a']].append((r['b'],-r['delta']%p))
    ph={an:av}
    for i in N:
        if i==an:continue
        votes=Counter((av+d2+d)%p for k,d in G[i] for k2,d2 in G[k] if k2==an)
        votes.update((av+d)%p for k,d in G[i] if k==an);ph[i]=votes.most_common(1)[0][0]
    for it in range(20):
        for i in N:
            if i!=an:ph[i]=Counter((ph[k]+d)%p for k,d in G[i]).most_common(1)[0][0]
    bad=sorted(r['id'] for r in j['readings'] if (ph[r['b']]-ph[r['a']]-r['delta'])%p);print('faults',len(bad),j['faults']);assert len(bad)==j['faults']
    return ','.join(str(ph[i]) for i in N)+'|'+','.join(bad)
save(28,[parse(),mesh()])
