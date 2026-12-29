exec(open('t.py').read().split('for st in')[0].replace("print(","(lambda *a:None)("))
from scipy.optimize import least_squares
def model(prm,n): a,b,f,c=prm; ph=2*np.pi*(f*n+c*n*n); return a*np.cos(ph)+b*np.sin(ph)
for st in pk[:8]:
    n=np.arange(70); x=p[st:st+70]
    best=None
    for f0 in np.arange(0.12,0.21,0.003):
        for c0 in np.arange(-0.0015,0.0016,0.0001):
            res,_=fit(x,2*np.pi*(f0*n+c0*n*n))
            if best is None or res<best[0]: best=(res,f0,c0)
    res,f0,c0=best; a,b=fit(x,2*np.pi*(f0*n+c0*n*n))[1]
    s=least_squares(lambda v:model(v,n)-x,[a,b,f0,c0],x_scale=[100,100,.001,.0001]).x
    r=np.sqrt(((model(s,n)-x)**2).mean())
    print(st,round(r),np.round(s[:2]),s[2],s[3],'14/f',14/s[2],'slope80',s[3]*2*(14/s[2])**2)
