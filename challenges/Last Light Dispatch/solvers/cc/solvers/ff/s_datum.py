import itertools, numpy as np
from collections import Counter
def solve(files):
    R=files['relative-control.json']; B=files['beacon-ranges.json']; ties=R['ties']; frames=R['frames']
    print(Counter((t['a'],t['b']) for t in ties))
    perms=[(p,s) for p in itertools.permutations(range(3)) for s in itertools.product((1,-1),repeat=3)]
    def app(T,l):
        sc,p,sg,t=T; return tuple(sc*sg[i]*l[p[i]]+t[i] for i in range(3))
    def fit(pts):   # pts: list of (global, local)
        best=None
        for sc in R['scales']:
            for p,sg in perms:
                c=Counter()
                for g,l in pts: c[tuple(g[i]-sc*sg[i]*l[p[i]] for i in range(3))]+=1
                t,cnt=c.most_common(1)[0]
                if best is None or cnt>best[0]: best=(cnt,(sc,p,sg,t))
        return best
    T={R['global_frame']:(1,(0,1,2),(1,1,1),(0,0,0))}
    ident=T[R['global_frame']]
    changed=True
    while changed:
        changed=False
        for f in frames:
            if f in T: continue
            pts=[]
            for t in ties:
                if t['a'] in T and t['b']==f: pts.append((app(T[t['a']],t['a_local']),tuple(t['b_local'])))
                if t['b'] in T and t['a']==f: pts.append((app(T[t['b']],t['b_local']),tuple(t['a_local'])))
            if len(pts)>=10:
                cnt,tr=fit(pts)
                if cnt>=10: T[f]=tr; changed=True; print(f,cnt,len(pts),tr)
    assert len(T)==len(frames)
    badc=sorted(t['id'] for t in ties if app(T[t['a']],t['a_local'])!=app(T[t['b']],t['b_local']))
    print('bad ties',len(badc))
    st=B['stations']; P=[np.array(app(T[s['frame']],s['local']),dtype=object) for s in st]; r=[s['squared_range'] for s in st]
    import random; random.seed(1); best=None
    lo,hi=B['bounds']
    for idx in itertools.combinations(range(len(st)),4):
        i0=idx[0]; A=[];b=[]
        for j in idx[1:]:
            A.append([2*(int(P[j][k])-int(P[i0][k])) for k in range(3)])
            b.append(sum(int(P[j][k])**2 for k in range(3))-sum(int(P[i0][k])**2 for k in range(3))-(r[j]-r[i0]))
        An=np.array(A,float)
        if abs(np.linalg.det(An))<1e-6: continue
        x=np.linalg.solve(An,np.array(b,float)); xi=np.rint(x).astype(int)
        if np.abs(x-xi).max()>1e-6 or xi.min()<lo or xi.max()>hi: continue
        inl=[i for i in range(len(st)) if sum((int(P[i][k])-int(xi[k]))**2 for k in range(3))==r[i]]
        if best is None or len(inl)>best[0]: best=(len(inl),tuple(xi),inl)
        if len(inl)>=B['genuine_ranges'] and False: break
    print(best[:2]); assert best[0]==B['genuine_ranges']
    badr=sorted(st[i]['id'] for i in range(len(st)) if i not in best[2])
    return '%d,%d,%d|%s|%s'%(*best[1],','.join(badc),','.join(badr))
