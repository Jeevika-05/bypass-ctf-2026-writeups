import json,hashlib,struct
# ---- part 1: circular convolution over F257
e=json.loads(open('rec13_1.json','rb').read())[0]['json'];p=e['p'];n=17
def solve(A,b):
    M=[r[:]+[v] for r,v in zip(A,b)];m=len(M);c=len(A[0]);r=0;piv=[]
    for col in range(c):
        pr=next((i for i in range(r,m) if M[i][col]%p),None)
        if pr is None: continue
        M[r],M[pr]=M[pr],M[r];iv=pow(M[r][col],-1,p);M[r]=[v*iv%p for v in M[r]]
        for i in range(m):
            if i!=r and M[i][col]: f=M[i][col];M[i]=[(a-f*b_)%p for a,b_ in zip(M[i],M[r])]
        piv.append(col);r+=1
    if any(M[i][c]%p for i in range(r,m)): return None
    return [M[i][c] for i in range(c)]
def circ(x): return [[x[(i-j)%n] for j in range(n)] for i in range(n)]
A=[];b=[]
for x,y in e['probes']: A+=circ(x);b+=y
k=solve(A,b);K=circ(k);msg=b''
for t in e['target']:
    xs=solve(K,t);msg+=bytes(v%256 for v in xs)
a1=msg.rstrip(b'\0').decode();print(a1,hashlib.sha256(a1.encode()).hexdigest()==e['answer_sha256'])
# ---- part 2: rotated bit bus
f=json.loads(open('rec13_2.json','rb').read())[0]['json'];P=f['probes']
perm={}
for j in range(32):
    best=None
    for i in range(32):
        for c in (0,1):
            m=sum((((x>>i)&1)^c)!=((y>>j)&1) for x,y in P)
            if best is None or m<best[0]: best=(m,i,c)
    perm[j]=best
print(sum(v[0] for v in perm.values()),sorted(v[1] for v in perm.values())==list(range(32)))
msg=b''
for y in f['target']:
    x=0
    for j,(m,i,c) in perm.items(): x|=(((y>>j)&1)^c)<<i
    msg+=struct.pack('<I',x)
a2=msg.rstrip(b'\0').decode();print(a2,hashlib.sha256(a2.encode()).hexdigest()==f['answer_sha256'])
open('ans/13.txt','w').write(a1+'\n'+a2)
