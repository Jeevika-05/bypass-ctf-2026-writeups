from lib import *
def knap():
    j=load(30,1,'budgets.json');I=j['items'];n=len(I);M=np.arange(1<<n,dtype=np.int32)
    tot=[np.zeros(1<<n,np.int16) for _ in range(4)]
    for i,it in enumerate(I):
        h=1<<i
        for t,v in zip(tot,it['costs']+[it['value']]):t[h:2*h]=t[:h]+v
    ok=(tot[0]<=j['budgets'][0])&(tot[1]<=j['budgets'][1])&(tot[2]<=j['budgets'][2]);v=np.where(ok,tot[3],-1);b=int(v.max())
    best=min(sorted(I[i]['id'] for i in range(n) if m>>i&1) for m in np.nonzero(v==b)[0].tolist())
    return '%d|%s'%(b,','.join(best))
def plate():
    j=load(30,2,'polygon.json');n=j['vertices'];C=j['diagonal_cost'];D={}
    def seg(a,b):return (0,()) if b-a==1 or (a==0 and b==n-1) else (C[a][b],((a,b),))
    for i in range(n-1):D[i,i+1]=(0,())
    for L in range(2,n):
        for i in range(n-L):
            k_=i+L;best=None
            for m in range(i+1,k_):
                x,y=D[i,m],D[m,k_];c=x[0]+y[0]
                if best is None or c<=best[0]:
                    v=(c,tuple(sorted(x[1]+y[1])))
                    if best is None or v<best:best=v
            s=seg(i,k_);D[i,k_]=(best[0]+s[0],tuple(sorted(best[1]+s[1])))
    c,d=D[0,n-1];assert len(d)==n-3;return '%d|%s'%(c,','.join('%d-%d'%x for x in d))
save(30,[knap(),plate()])
