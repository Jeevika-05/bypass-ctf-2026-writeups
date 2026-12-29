import json,hashlib
e=json.load(open('page10.json'))['evidence'][0]['json']
p=e['p'];n=17
def solve(A,b):  # A n x n mod p, returns x or None
    M=[r[:]+[v] for r,v in zip(A,b)];m=len(M);c=len(A[0])
    r=0;piv=[]
    for col in range(c):
        pr=next((i for i in range(r,m) if M[i][col]%p),None)
        if pr is None: continue
        M[r],M[pr]=M[pr],M[r];iv=pow(M[r][col],-1,p);M[r]=[v*iv%p for v in M[r]]
        for i in range(m):
            if i!=r and M[i][col]: f=M[i][col];M[i]=[(a-f*b_)%p for a,b_ in zip(M[i],M[r])]
        piv.append(col);r+=1
    if any(M[i][c]%p for i in range(r,m)): return None
    assert len(piv)==c
    return [M[i][c] for i in range(c)]
def circ(x): return [[x[(i-j)%n] for j in range(n)] for i in range(n)]  # y_i = sum_j x[(i-j)] k_j
# find kernel using all probes (overdetermined), try both directions
for d in (0,1):
    A=[];b=[]
    for pr in e['probes']:
        x,y=pr[d],pr[1-d]
        A+=circ(x); b+=y
    k=solve(A,b); print(d,'kernel',k)
    if k:
        K=circ(k) # y = conv(k,x): matrix of k acting on x
        # observations o = k*x -> solve for x
        for t in e['target']:
            xs=solve(K,t); print(' deconv',xs, bytes(v%256 for v in xs) if xs else None)
