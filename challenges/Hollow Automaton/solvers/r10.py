from lib import *
def feistel():
    j=load(10,1);F={};G={}
    for x,y in j['probes']:
        L,R=x>>4,x&15;l,r=y>>4,y&15
        assert F.setdefault(R,L^l)==L^l and G.setdefault(l,R^r)==R^r
    out=[]
    for c in j['target']:
        l,r=c>>4,c&15;R=r^G[l];out.append(chr((l^F[R])<<4|R))
    return chk(j,''.join(out))
def rat():
    j=load(10,2,'fractional.json');p=j['prime']
    A=[[pow(x,i,p) for i in range(6)]+[-y*pow(x,i,p)%p for i in range(4)] for x,y in j['rows']];b=[y*pow(x,4,p)%p for x,y in j['rows']]
    s=ransac(A,b,p,len(A)-j['faults']);bad=sorted(x for (x,y),a,v in zip(j['rows'],A,b) if (sum(k*int(c) for k,c in zip(a,s))-v)%p)
    return '%s|%s|%s'%(','.join(map(str,s[:6])),','.join(map(str,list(s[6:])+[1])),','.join(map(str,bad)))
save(10,[feistel(),rat()])
