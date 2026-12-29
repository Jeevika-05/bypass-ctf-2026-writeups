import zlib,struct
W='work/'
R=lambda n:open(W+n+'.bin','rb').read()
T=R('TRCE');P=R('PROG');TERM=R('TERM')
def dec(p): # physical -> op,a,b
    return (2,1,5,4,0,6,3)[p[2]^0x5c],p[1]^0xa3,p[0]^0x9f
rol=lambda x,n:((x<<(n&7))|(x>>(8-(n&7))))&255
def run(c,ins):
    c=list(c)
    for op,a,b in ins:
        if op==0:c[a]^=b
        elif op==1:c[a]=(c[a]+b)&255
        elif op==2:c[a]=rol(c[a],b)
        elif op==3:c[a],c[b]=c[b],c[a]
        elif op==4:c[a]=(c[a]+c[b])&255
        elif op==5:c[a]=c[a]*(2*b+1)&255
        elif op==6:c[a]^=c[b]
        else:raise ValueError(op)
    return c
def inv(c,ins):
    c=list(c)
    for op,a,b in reversed(ins):
        if op==0:c[a]^=b
        elif op==1:c[a]=(c[a]-b)&255
        elif op==2:c[a]=rol(c[a],-b)
        elif op==3:c[a],c[b]=c[b],c[a]
        elif op==4:c[a]=(c[a]-c[b])&255
        elif op==5:c[a]=c[a]*pow(2*b+1,-1,256)&255
        elif op==6:c[a]^=c[b]
    return c
def traces():
    i=0
    while i<len(T):
        n=T[i];bf=T[i+1:i+81];ph=T[i+81:i+81+3*n];ex=T[i+81+3*n:i+161+3*n]
        i+=161+3*n
        yield bf,[ph[j:j+3] for j in range(0,3*n,3)],ex
if __name__=='__main__':
    from collections import Counter
    tr=list(traces());print(len(tr),[len(t[1]) for t in tr])
    bad=Counter()
    for k,(b,ph,e) in enumerate(tr):
        d=[dec(p) for p in ph]
        for j,x in enumerate(d):
            if x[0]>6 or x[1]>79 or (x[0] in(3,4,6) and x[2]>79):bad[k]+=1
    print('bad',bad)
    d=[dec(P[j:j+3]) for j in range(0,len(P),3)]
    print('PROG',len(d),'bad',[(j,x) for j,x in enumerate(d) if x[0]>6 or x[1]>79 or (x[0] in(3,4,6) and x[2]>79)][:20], Counter(x[0] for x in d))
