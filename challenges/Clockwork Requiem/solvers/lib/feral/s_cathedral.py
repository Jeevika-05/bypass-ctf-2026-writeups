from fp import *
def solve(d):
    p=d['modulus']; k=d['degree_each']; e=d['bad_pairs']
    rows=[(r['x'],r['unordered_pair']) for r in d['rows'] if r['unordered_pair']]
    S=berlekamp_welch([(x,sum(v)%p) for x,v in rows],k,e,p)
    M=berlekamp_welch([(x,v[0]*v[1]%p) for x,v in rows],2*k,e,p)
    assert S and M
    D=[(sum(S[i]*S[n-i] for i in range(max(0,n-k),min(k,n)+1))-4*M[n])%p for n in range(2*k+1)]
    R=poly_sqrt(D,p); h=(p+1)//2
    P=[(a+b)*h%p for a,b in zip(S,R)]; Q=[(a-b)*h%p for a,b in zip(S,R)]
    bad=sorted(x for x,v in rows if sorted([ev(P,x,p),ev(Q,x,p)])!=sorted(v))
    assert len(bad)==e,(len(bad),)
    lo,hi=sorted([P,Q]); f=lambda c:','.join(map(str,c))
    return f(lo)+'|'+f(hi)+'|'+f(bad)
