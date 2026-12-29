from lib import *
from sympy.ntheory.modular import crt
def mirror():
    j=load(18,1);ms=[];rs=[]
    for p,s,pr,a,b,q,c in j['rows']:
        f=[v for v in range(p) if (v*v-s*v+pr)%p==0 and (a*v*v+b*v-q)%p==0 and (v**3+3*v+5-c)%p==0]
        assert len(f)==1,(p,f);ms.append(p);rs.append(f[0])
    return chk(j,str(int(crt(ms,rs)[0])))
def traj():
    j=load(18,2,'tracks.json');F=sorted((f['tick'],set(map(tuple,f['points']))) for f in j['frames']);x0,y0=j['anchored_position']
    V=range(j['velocity_bounds'][0],j['velocity_bounds'][1]+1);A=range(j['acceleration_bounds'][0],j['acceleration_bounds'][1]+1)
    C=[(v,a) for v in V for a in A];sols=[]
    X=[{px for px,_ in s} for _,s in F];Y=[{py for _,py in s} for _,s in F]
    pos=lambda o,c,t:o+c[0]*t+c[1]*t*(t-1)//2
    cx=[c for c in C if all(pos(x0,c,t) in X[i] for i,(t,_) in enumerate(F))];cy=[c for c in C if all(pos(y0,c,t) in Y[i] for i,(t,_) in enumerate(F))]
    for a in cx:
        for b in cy:
            tr=[(pos(x0,a,t),pos(y0,b,t)) for t,_ in F]
            if all(q in F[i][1] for i,q in enumerate(tr)):sols.append('%d,%d,%d,%d,%d,%d|%s'%(x0,y0,a[0],b[0],a[1],b[1],';'.join('%d,%d'%q for q in tr)))
    print(len(sols),sols);assert len(sols)==1;return sols[0]
save(18,[mirror(),traj()])
