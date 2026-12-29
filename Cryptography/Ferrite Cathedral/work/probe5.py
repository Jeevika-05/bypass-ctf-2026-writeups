import itertools
P=65539
src=open('work/probe4.py').read().split('for s in (0,1):')[0]
exec(src)
for s in (0,1):
    rows=d['streams'][s]['calibration']
    # drop up to 2 rows and look for a conic in (y,export)
    ms=[(a,b) for a in range(3) for b in range(3-a)]
    for k in (0,1,2):
        hits=[]
        for drop in itertools.combinations(range(13),k):
            sub=[r for i,r in enumerate(rows) if i not in drop]
            N=rank_null([[pow(r[2],a,P)*pow(r[3],b,P)%P for a,b in ms] for r in sub])
            if N: hits.append((drop,N[0]))
        if hits: break
    print('stream',s,'dropped',[h[0] for h in hits])
    F=dict(zip(ms,hits[0][1])); print(F)
    # factor into two lines y = m e + c
    R=[x for x in range(P) if (x*x+F[(1,1)]*x+F[(0,2)])%P==0] if F[(2,0)]==1 else []
    print('roots',R)
    for r in R:
        m=r
        cs=collections_c={}
        for row in rows:
            c=(row[2]-m*row[3])%P; cs[c]=cs.get(c,0)+1
        print(' slope',m,'intercepts',sorted(cs.items(),key=lambda t:-t[1])[:3])
