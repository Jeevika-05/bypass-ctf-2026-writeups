import json,random
# ---- part 1: projection calc (no z3: random-subset Gaussian elimination mod a prime)
d=json.loads(open('rec15_1.json','rb').read())[0]['json'];W,H=d['width'],d['height'];N=W*H
P=1000003
fixed=[([1 if i//W==r else 0 for i in range(N)],d['row_totals'][r]) for r in range(H)]
fixed+=[([1 if i%W==c else 0 for i in range(N)],d['column_totals'][c]) for c in range(W)]
meas=[(m['mask'],m['reading']) for m in d['measurements']]
def add(basis,mask,val):
    row=[v%P for v in mask]+[val%P]
    for col,b in basis.items():
        f=row[col]
        if f: row=[(a-f*c)%P for a,c in zip(row,b)]
    piv=next((i for i in range(N) if row[i]),None)
    if piv is None: return
    iv=pow(row[piv],-1,P);row=[a*iv%P for a in row]
    for col,b in basis.items():
        f=b[piv]
        if f: basis[col]=[(a-f*c)%P for a,c in zip(b,row)]
    basis[piv]=row
base={}
for mk,v in fixed: add(base,mk,v)
rng=random.Random(15);grids=set();tries=0;first=None
while first is None or tries<3*first:   # keep sampling after the first hit to look for a second grid
    tries+=1;basis=dict(base)
    for k in rng.sample(range(len(meas)),len(meas)):
        add(basis,*meas[k])
        if len(basis)==N: break
    g=[basis[i][N] for i in range(N)]
    if any(v>d['max_cell'] for v in g): continue
    if any(sum(a*b for a,b in zip(mk,g))!=v for mk,v in fixed): continue
    if sum(sum(a*b for a,b in zip(mk,g))!=v for mk,v in meas)==d['faults']:
        grids.add(tuple(g));first=first or tries
print('tries',tries,'distinct grids',len(grids));assert len(grids)==1;g=list(grids.pop())
# damaged IDs must be exactly those violating equations for the grid
dmg=[m['id'] for m in d['measurements'] if sum(a*b for a,b in zip(m['mask'],g))!=m['reading']]
print(len(dmg),dmg)
a1=''.join(map(str,g))+'|'+','.join(sorted(dmg));print(a1)
# ---- part 2: twin choirs (same as WLF p01)
e=json.loads(open('rec15_2.json','rb').read())[0]['json'];p=e['modulus']
rows=[r for r in e['rows'] if r['unordered_pair']]
def interp(pts):
    n=len(pts);res=[0]*n
    for i,(xi,yi) in enumerate(pts):
        num=[1];den=1
        for j,(xj,_) in enumerate(pts):
            if j==i: continue
            num=[((num[k-1] if k>0 else 0)-xj*(num[k] if k<len(num) else 0))%p for k in range(len(num)+1)];den=den*(xi-xj)%p
        c=yi*pow(den,-1,p)%p
        for k in range(n): res[k]=(res[k]+c*num[k])%p
    return res
def ev(c,xv):
    r=0
    for a in reversed(c): r=(r*xv+a)%p
    return r
SS=[(r['x'],sum(r['unordered_pair'])%p,r['unordered_pair'][0]*r['unordered_pair'][1]%p) for r in rows]
random.seed(1)
while True:
    sub=random.sample(SS,8);h=interp([(a,b) for a,b,_ in sub]);good=[t for t in SS if ev(h,t[0])==t[1]]
    if len(good)>=len(SS)-e['bad_pairs']: break
bad=sorted(t[0] for t in SS if t not in good);print(len(bad))
def sqrt(dv):
    if dv==0: return [0]
    if pow(dv,(p-1)//2,p)!=1: return []
    q=p-1;sh=0
    while q%2==0:q//=2;sh+=1
    z=3
    while pow(z,(p-1)//2,p)!=p-1:z+=1
    m=sh;c=pow(z,q,p);t=pow(dv,q,p);r=pow(dv,(q+1)//2,p)
    while t!=1:
        i=0;tt=t
        while tt!=1:tt=tt*tt%p;i+=1
        b=pow(c,1<<(m-i-1),p);m=i;c=b*b%p;t=t*c%p;r=r*b%p
    return [r,p-r]
roots={};inv2=pow(2,-1,p)
for xv,sv,pv in good:
    r=sqrt((sv*sv-4*pv)%p);roots[xv]=[(sv+r[0])*inv2%p,(sv-r[0])*inv2%p] if len(r)==2 else [sv*inv2%p]*2
xs=[t[0] for t in good];base=xs[:8];found=None
for mask in range(128):
    pts=[(base[0],roots[base[0]][0])]+[(base[i+1],roots[base[i+1]][(mask>>i)&1]) for i in range(7)]
    f=interp(pts)
    if all(ev(f,xv) in roots[xv] for xv in xs): found=f;break
h=interp([(a,b) for a,b,_ in good[:8]]);gg=[(a-b)%p for a,b in zip(h,found)]
a,b2=sorted([found,gg])
a2='|'.join([','.join(map(str,a)),','.join(map(str,b2)),','.join(map(str,bad))]);print(a2)
open('ans/15.txt','w').write(a1+'\n'+a2)
