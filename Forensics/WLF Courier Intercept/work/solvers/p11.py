import json,random,hashlib
e=json.load(open('page11.json'))['evidence'][0]['json'];p=e['p']
rows=[]
for a,b,c in e['shares']:
    xs=[x for x in range(1,101) if (x*x+17*x+9)%p==a]
    assert len(xs)==1; x=xs[0]
    print(x,(x**3+3*x)%p==b,end='; ')
    rows.append((x,c))
print()
def interp(pts):
    n=len(pts);res=[0]*n
    for i,(xi,yi) in enumerate(pts):
        num=[1];den=1
        for j,(xj,_) in enumerate(pts):
            if j==i: continue
            num=[((num[k-1] if k>0 else 0)-xj*(num[k] if k<len(num) else 0))%p for k in range(len(num)+1)]
            den=den*(xi-xj)%p
        c=yi*pow(den,-1,p)%p
        for k in range(n): res[k]=(res[k]+c*num[k])%p
    return res
def ev(c,x):
    r=0
    for a in reversed(c): r=(r*x+a)%p
    return r
random.seed(2)
while True:
    co=interp(random.sample(rows,12))
    bad=[r for r in rows if ev(co,r[0])!=r[1]]
    if len(bad)==9: break
print(len(bad))
ans=','.join(map(str,co)); print(ans)
print(hashlib.sha256(ans.encode()).hexdigest()==e['answer_sha256'])
open('ans/11.txt','w').write(ans)
