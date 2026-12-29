import numpy as np
exec(open('align.py').read().split("for name,")[0])
rng=np.random.default_rng(1)
n=4000
sx=rng.integers(0,N-1,n); sy=rng.integers(0,N-1,n)
for name,src,dst,first,second in (('R->B',P,Q,vr,vb),('B->R',Q,P,vb,vr)):
    (x1,y1),(x2,y2)=src; (u1,v1),(u2,v2)=dst
    dx,dy=(x2-x1)%N,(y2-y1)%N; du,dv=(u2-u1)%N,(v2-v1)%N
    # M*(dx,dy)=(du,dv): one column is free, the other follows
    best=[]
    for p in range(N):
        q=np.arange(N)[:,None]
        if dx:
            b=p*np.ones_like(q); d=q; a_=(du-b*dy)*inv(dx)%N; c=(dv-d*dy)*inv(dx)%N
        else:
            a_=p*np.ones_like(q); c=q; b=(du-a_*dx)*inv(dy)%N; d=(dv-c*dx)*inv(dy)%N
        tx=(u1-a_*x1-b*y1)%N; ty=(v1-c*x1-d*y1)%N
        def comb(x,y): return first[y,x]^second[(c*x+d*y+ty)%N,(a_*x+b*y+tx)%N]
        c0=comb(sx,sy)
        for k,c1 in enumerate((comb(sx+1,sy),comb(sx,sy+1))):
            z=c0^c1
            s=np.maximum.reduce([(z==0).mean(1),((z&1)==0).mean(1)-.25,((z&2)==0).mean(1)-.25])
            i=int(s.argmax()); best.append((float(s[i]),p,i,k))
    best.sort(reverse=True)
    print(name,best[:6])
