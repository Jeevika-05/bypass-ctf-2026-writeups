def solve(d):
    fr=d['frames']; x0,y0=d['anchored_position']; (vlo,vhi)=d['velocity_bounds']; (alo,ahi)=d['acceleration_bounds']
    sets=[(f['tick'],set(map(tuple,f['points']))) for f in fr]
    sols=[]
    pos=lambda p0,v,a,t:p0+v*t+a*t*(t-1)//2
    for vx in range(vlo,vhi+1):
        for ax in range(alo,ahi+1):
            xs=[pos(x0,vx,ax,t) for t,_ in sets]
            # x must appear in each frame
            if not all(any(p[0]==x for p in s) for x,(t,s) in zip(xs,sets)): continue
            for vy in range(vlo,vhi+1):
                for ay in range(alo,ahi+1):
                    if all((x,pos(y0,vy,ay,t)) in s for x,(t,s) in zip(xs,sets)): sols.append((vx,vy,ax,ay))
    print('solutions',sols); assert len(sols)==1
    vx,vy,ax,ay=sols[0]
    coords=';'.join('%d,%d'%(pos(x0,vx,ax,t),pos(y0,vy,ay,t)) for t,_ in sets)
    return '%d,%d,%d,%d,%d,%d|%s'%(x0,y0,vx,vy,ax,ay,coords)
