import json,sys,itertools
P=65539
d=json.load(open(sys.argv[1]))
def rank_null(M):
    M=[r[:] for r in M]; n=len(M[0]); piv=[]; k=0
    for c in range(n):
        s=next((i for i in range(k,len(M)) if M[i][c]),None)
        if s is None: continue
        M[k],M[s]=M[s],M[k]; inv=pow(M[k][c],-1,P); M[k]=[v*inv%P for v in M[k]]
        for i in range(len(M)):
            if i!=k and M[i][c]:
                f=M[i][c]; M[i]=[(a-f*b)%P for a,b in zip(M[i],M[k])]
        piv.append(c); k+=1
    free=[c for c in range(n) if c not in piv]
    N=[]
    for f in free:
        v=[0]*n; v[f]=1
        for i,c in enumerate(piv): v[c]=-M[i][f]%P
        N.append(v)
    return N
names=['x','t','y','e']
def monos(vars_,deg):
    return [m for k in range(deg+1) for m in itertools.combinations_with_replacement(vars_,k)]
def ev(m,row):
    r=1
    for i in m: r=r*row[i]%P
    return r
for vs,deg in [((1,2,3),1),((1,2,3),2),((0,1,2,3),1),((0,1,2,3),2),((1,2,3),3),((2,3),3),((2,3),4)]:
    ms=monos(vs,deg)
    for si,s in enumerate([0,1,'both']):
        rows=d['streams'][0]['calibration']+d['streams'][1]['calibration'] if s=='both' else d['streams'][s]['calibration']
        if len(ms)>len(rows): continue
        N=rank_null([[ev(m,r) for m in ms] for r in rows])
        if N:
            print(vs,deg,s,len(N))
            for v in N[:3]: print('  ',{''.join(names[i] for i in m) or '1':c for m,c in zip(ms,v) if c})
