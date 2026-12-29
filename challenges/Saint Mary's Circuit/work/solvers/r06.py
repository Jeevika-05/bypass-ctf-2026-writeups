import json,hashlib,random,itertools
# ---- part 1: integer lifts
d=json.loads(open('rec06_1.json','rb').read())[0]['json']
cells=[int(x) for x in d['terminal']]
for i,j,c in reversed(d['operations']):
    assert i!=j
    cells[i]-=c*cells[j]**2
a1=','.join(map(str,cells));print(a1,hashlib.sha256(a1.encode()).hexdigest()==d['answer_sha256'])
# ---- part 2: affine map over F257
e=json.loads(open('rec06_2.json','rb').read())[0]['json'];p=e['p'];P=e['probes'];n=6
def solve_lin(M,rhs):  # M (m x k), rhs list of vectors; returns solution matrix k x len(rhs[0]) or None
    m=len(M);k=len(M[0]);w=len(rhs[0])
    A=[M[i][:]+rhs[i][:] for i in range(m)];r=0;piv=[]
    for c in range(k):
        pr=next((i for i in range(r,m) if A[i][c]%p),None)
        if pr is None: return None
        A[r],A[pr]=A[pr],A[r];iv=pow(A[r][c],-1,p);A[r]=[v*iv%p for v in A[r]]
        for i in range(m):
            if i!=r and A[i][c]:
                f=A[i][c];A[i]=[(a-f*b)%p for a,b in zip(A[i],A[r])]
        r+=1
    for i in range(r,m):
        if any(A[i][k:]): return None
    return [A[i][k:] for i in range(k)]
random.seed(1)
while True:
    sub=random.sample(P,n+1)
    sol=solve_lin([x+[1] for x,y in sub],[y for x,y in sub])  # (n+1) x n : rows = coefficient for x_i then const
    if sol is None: continue
    bad=0
    for x,y in P:
        pred=[sum(sol[i][j]*x[i] for i in range(n))+sol[n][j] for j in range(n)]
        bad+=sum((pj%p)!=yj for pj,yj in zip(pred,y))
    if bad<=5: break
print('bad cells',bad)
# invert: y = x*Msol + b  (row vector): solve for x
Mx=[[sol[i][j] for i in range(n)] for j in range(n)]  # y_j = sum_i Mx[j][i] x_i + b_j
msg=b''
for y in e['target']:
    x=solve_lin(Mx,[[(y[j]-sol[n][j])%p] for j in range(n)])
    xs=[v[0] for v in x];assert all(v<256 for v in xs),xs
    msg+=bytes(xs)
a2=msg.rstrip(b'\0').decode();print(a2,hashlib.sha256(a2.encode()).hexdigest()==e['answer_sha256'])
open('ans/6.txt','w').write(a1+'\n'+a2)
