import numpy as np
from PIL import Image
N=353
a=np.array(Image.open('work/The_Brick_Tax.png')).astype(int)
R=(a[3::6,3::6,0]-a[3::6,3::6,1]); B=(a[3::6,3::6,2]-a[3::6,3::6,1])
vr=((-R)//2)%4; vb=((-B)//2)%4
P=[(5,68),(347,68)]; Q=[(73,301),(279,199)]
X,Y=np.meshgrid(np.arange(N),np.arange(N))
def inv(v): return pow(v%N,N-2,N)
def solve(src,dst,refl):
    (x1,y1),(x2,y2)=src; (u1,v1),(u2,v2)=dst
    dx,dy=x2-x1,y2-y1
    if refl: dy=-dy
    du,dv=u2-u1,v2-v1
    den=inv(dx*dx+dy*dy)
    al=(du*dx+dv*dy)*den%N; be=(dv*dx-du*dy)*den%N
    s=-1 if refl else 1
    M=((al,(-be*s)%N),(be,(al*s)%N))
    t=((u1-M[0][0]*x1-M[0][1]*y1)%N,(v1-M[1][0]*x1-M[1][1]*y1)%N)
    return M,t
def score(c):
    h=np.bincount(c.ravel(),minlength=4)/c.size
    ent=-(h[h>0]*np.log2(h[h>0])).sum()
    return ent,(c[:,1:]==c[:,:-1]).mean(),(c[1:]==c[:-1]).mean()
for name,(src,dst,first,second) in {'R->B':(P,Q,vr,vb),'B->R':(Q,P,vb,vr)}.items():
    for refl in (False,True):
        M,t=solve(src,dst,refl)
        u=(M[0][0]*X+M[0][1]*Y+t[0])%N; v=(M[1][0]*X+M[1][1]*Y+t[1])%N
        w=second[v,u]
        print(name,'refl' if refl else 'rot','M',M,'t',t)
        for op,c in (('xor',first^w),('sub',(first-w)%4),('add',(first+w)%4)):
            ent,h,vv=score(c)
            print('   ',op,round(ent,4),round(h,4),round(vv,4))
            if ent<1.99 or h>0.27 or vv>0.27:
                Image.fromarray((c*85).astype(np.uint8)).resize((N*3,N*3),Image.NEAREST).save(f'work/{name[0]}_{int(refl)}_{op}.png')
