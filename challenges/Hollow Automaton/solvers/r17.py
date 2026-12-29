from lib import *
def roots():
    j=load(17,1);p=j['p'];x=np.arange(p,dtype=np.int64);v=np.zeros(p,np.int64)
    for c in j['coefficients'][::-1]:v=(v*x+c)%p
    return chk(j,','.join(map(str,np.nonzero(v==0)[0].tolist())))
def rec():
    j=load(17,2,'recurrence.json');q=j['modulus'];n=j['order'];T=j['traces']
    A=[t[:n][::-1] for t in T];b=[t[n] for t in T]
    c=[int(v) for v in ransac(A,b,q,int(len(T)*0.7))]
    s=list(j['terminal_seed'])
    for _ in range(32):s.append(sum(a*x for a,x in zip(c,s[::-1]))%q)
    return ','.join(map(str,c))+'|'+','.join(map(str,s[n:]))
save(17,[roots(),rec()])
