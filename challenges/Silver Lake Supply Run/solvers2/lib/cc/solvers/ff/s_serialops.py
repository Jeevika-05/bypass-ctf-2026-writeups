import hashlib
def solve(d):
    p=d['p']; by={}
    for L,x,y in d['probes']: by.setdefault(L,[]).append((x,y))
    aff={}
    for L,pts in by.items():
        (x1,y1),(x2,y2)=pts[0],next(q for q in pts if q[0]!=pts[0][0])
        a=(y1-y2)*pow(x1-x2,-1,p)%p; b=(y1-a*x1)%p
        bad=sum((a*x+b)%p!=y for x,y in pts); print(L,a,b,'bad',bad,'of',len(pts)); aff[L]=(a,b)
    v=d['terminal']
    for L in reversed(d['program']):
        a,b=aff[L]; v=(v-b)*pow(a,-1,p)%p
    ans=str(v); print('sha ok',hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256'])
    return ans
