from lib import *
def aff():
    j=load(16,1);p=j['p'];d=defaultdict(list)
    for o,x,y in j['probes']:d[o].append((x,y))
    F={}
    for o,L in d.items():
        (x,y),(u,v)=L[0],L[1];a=(y-v)*pow(x-u,-1,p)%p;b=(y-a*x)%p
        assert all((a*s+b-t)%p==0 for s,t in L);F[o]=(a,b)
    c=j['terminal']
    for o in reversed(j['program']):a,b=F[o];c=(c-b)*pow(a,-1,p)%p
    return chk(j,str(c))
def film():
    j=load(16,2);flat=[]
    for y,px,m in sorted(j['rows']):
        r=[v^m^17 for v in px]
        if y%2:r=r[::-1]
        flat+=r
    A=j['alphabet'];return chk(j,''.join(A[flat[i]] for i in j['indices']))
save(16,[aff(),film()])
