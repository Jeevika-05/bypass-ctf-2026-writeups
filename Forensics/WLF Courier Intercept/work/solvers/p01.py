import json,random,itertools
p=65537
rows=[r for r in json.load(open('page01.json'))['evidence'][0]['json']['rows'] if r['unordered_pair']]
def interp(pts):  # returns coeff list const-first
    n=len(pts); res=[0]*n
    for i,(xi,yi) in enumerate(pts):
        num=[1]; den=1
        for j,(xj,_) in enumerate(pts):
            if j==i: continue
            num=[( (num[k-1] if k>0 else 0) - xj*(num[k] if k<len(num) else 0))%p for k in range(len(num)+1)]
            den=den*(xi-xj)%p
        c=yi*pow(den,-1,p)%p
        for k in range(n): res[k]=(res[k]+c*num[k])%p
    return res
def ev(c,x):
    r=0
    for a in reversed(c): r=(r*x+a)%p
    return r
S=[(r['x'],sum(r['unordered_pair'])%p,r['unordered_pair'][0]*r['unordered_pair'][1]%p) for r in rows]
random.seed(1)
best=None
while True:
    sub=random.sample(S,8)
    h=interp([(x,s) for x,s,_ in sub])
    good=[t for t in S if ev(h,t[0])==t[1]]
    if len(good)>=len(S)-9: break
print(len(S),len(good))
bad=sorted(t[0] for t in S if t not in good)
print('bad',bad,len(bad))
def sqrt(d):
    if d==0: return [0]
    if pow(d,(p-1)//2,p)!=1: return []
    # p=65537 ≡1 mod 4: Tonelli-Shanks
    q=p-1;s=0
    while q%2==0:q//=2;s+=1
    z=3
    while pow(z,(p-1)//2,p)!=p-1:z+=1
    m=s;c=pow(z,q,p);t=pow(d,q,p);r=pow(d,(q+1)//2,p)
    while t!=1:
        i=0;tt=t
        while tt!=1:tt=tt*tt%p;i+=1
        b=pow(c,1<<(m-i-1),p);m=i;c=b*b%p;t=t*c%p;r=r*b%p
    return [r,p-r]
roots={}
for x,s,pr in good:
    d=(s*s-4*pr)%p
    r=sqrt(d); assert r,x
    inv2=pow(2,-1,p)
    roots[x]=[ (s+r[0])*inv2%p, (s-r[0])*inv2%p ] if len(r)==2 else [s*inv2%p]*2
xs=[t[0] for t in good]
base=xs[:8]
found=None
for mask in range(128):
    pts=[(base[0],roots[base[0]][0])]+[(base[i+1],roots[base[i+1]][(mask>>i)&1]) for i in range(7)]
    f=interp(pts)
    if all(ev(f,x) in roots[x] for x in xs):
        h=[( [t for t in good if t[0]==0][0] ) ] if False else None
        found=f;break
assert found
f=found
# g = h - f
h=interp([(x,s) for x,s,_ in good[:8]])
g=[(a-b)%p for a,b in zip(h,f)]
assert all(ev(f,x)*ev(g,x)%p==pr for x,s,pr in good)
print(f,g, f[7]!=0 and g[7]!=0)
a,b=sorted([f,g])
ans='|'.join([','.join(map(str,a)),','.join(map(str,b)),','.join(map(str,bad))])
print(ans); open('ans/1.txt','w').write(ans)
