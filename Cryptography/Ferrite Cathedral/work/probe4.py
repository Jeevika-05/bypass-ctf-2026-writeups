import json,sys,itertools
sys.argv=sys.argv
P=65539
exec(open('work/probe3.py').read().split('names=')[0].replace("d=json.load(open(sys.argv[1]))",""))
d=json.load(open('work/Ferrite_Cathedral.json'))
inv=lambda a:pow(a,-1,P)
def sqrt(n):
    n%=P
    for r in range(P//2+1):
        if r*r%P==n: return r
for s in (0,1):
    rows=d['streams'][s]['calibration']
    for deg in (1,2):
        ms=[(a,b) for a in range(deg+1) for b in range(deg+1-a)]  # y^a e^b
        N=rank_null([[pow(r[2],a,P)*pow(r[3],b,P)%P for a,b in ms] for r in rows])
        print('stream',s,'deg',deg,'null',len(N))
        for v in N:
            F={m:c for m,c in zip(ms,v) if c}; print(F)
            A=F.get((2,0),0);B=F.get((1,1),0);C=F.get((0,2),0);D=F.get((1,0),0);E=F.get((0,1),0);G=F.get((0,0),0)
            det=(4*A*C*G+B*D*E-A*E*E-C*D*D-G*B*B)%P
            disc=(B*B-4*A*C)%P
            print(' det',det,'disc',disc,'sqrt',sqrt(disc))
    # tag = a x + b
    best=None
    for r1,r2 in itertools.combinations(rows,2):
        a=(r1[1]-r2[1])*inv(r1[0]-r2[0])%P; b=(r1[1]-a*r1[0])%P
        n=sum((a*r[0]+b-r[1])%P==0 for r in rows)
        if not best or n>best[0]: best=(n,a,b)
    print('tag=ax+b',best)
