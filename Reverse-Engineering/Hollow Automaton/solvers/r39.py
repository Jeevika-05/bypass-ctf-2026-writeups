from lib import *
import zlib
def filt():
    j=load(39,1,'impulse-calibration.json');s=load(39,1,'shuffled-ring.json');T=j['trials'];p=1000003
    A=[x[1:]+[1] for x,y in T];b=[y-x[0] for x,y in T]
    w=ransac(A,b,p,len(T)-j['faults']);w=[int(v) if v<p//2 else int(v)-p for v in w];h=[1]+w[:8];bias=w[8]
    Y=s['samples'];n=len(Y)
    for r in range(n):
        y=Y[r:]+Y[:r];x=s['history_oldest_first'][:]
        for v in y:
            c=v-bias-sum(h[k]*x[-k] for k in range(1,9))
            if not 0<=c<128:break
            x.append(c)
        else:
            m=bytes(x[8:])
            if zlib.crc32(m)==s['message_crc32']:return m.decode()+'|'+','.join(map(str,h+[bias]))
def scans():
    j=load(39,2,'clouds.json');G=j['global'];out=[]
    for sc in sorted(j['scans'],key=lambda s:s['id']):
        sols=[]
        for perm in itertools.permutations(range(3)):
            for sg in itertools.product((1,-1),repeat=3):
                c=Counter(tuple(g[a]-sg[a]*q[perm[a]] for a in range(3)) for q in sc['points'] for g in G)
                t,n=c.most_common(1)[0]
                if n>=j['matching_points']:sols.append(perm+sg+t)
        assert len(sols)==1,sols;out.append(sc['id']+':'+','.join(map(str,sols[0])))
    return ';'.join(out)
a=filt();assert a;save(39,[a,scans()])
