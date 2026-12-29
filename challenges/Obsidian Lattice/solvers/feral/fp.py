import random
def linsolve(A,b,p):
    n=len(A[0]); M=[row[:]+[v] for row,v in zip(A,b)]; piv=[]; r=0
    for c in range(n):
        pr=next((i for i in range(r,len(M)) if M[i][c]%p),None)
        if pr is None: continue
        M[r],M[pr]=M[pr],M[r]; iv=pow(M[r][c],-1,p); M[r]=[v*iv%p for v in M[r]]
        for i in range(len(M)):
            if i!=r and M[i][c]%p:
                f=M[i][c]; M[i]=[(a-f*bb)%p for a,bb in zip(M[i],M[r])]
        piv.append(c); r+=1
    if any(M[i][n]%p for i in range(r,len(M))): return None
    x=[0]*n
    for i,c in enumerate(piv): x[c]=M[i][n]
    return x
def ev(c,x,p):
    r=0
    for a in reversed(c): r=(r*x+a)%p
    return r
def berlekamp_welch(pts,deg,e,p):
    # Q(x)=y*E(x), E monic degree e, Q degree deg+e
    A=[[pow(x,i,p) for i in range(deg+e+1)]+[(-y*pow(x,i,p))%p for i in range(e)] for x,y in pts]
    b=[y*pow(x,e,p)%p for x,y in pts]
    s=linsolve(A,b,p)
    if s is None: return None
    Q=s[:deg+e+1]; E=s[deg+e+1:]+[1]; q=[0]*(deg+1); R=Q[:]
    for i in range(deg,-1,-1):
        q[i]=R[i+e]
        for j in range(e+1): R[i+j]=(R[i+j]-q[i]*E[j])%p
    return q if not any(R) else None
def poly_sqrt(D,p):
    n=len(D)-1; assert n%2==0; m=n//2
    l=next((v for v in range(1,p) if v*v%p==D[n]),None)
    if l is None: return None
    s=[0]*(m+1); s[m]=l; iv=pow(2*l,-1,p)
    for k in range(1,m+1):
        t=sum(s[m-i]*s[m-k+i] for i in range(1,k))
        s[m-k]=(D[n-k]-t)*iv%p
    return s
