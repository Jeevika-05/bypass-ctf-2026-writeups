import json,itertools
from collections import Counter
e=json.load(open('page12.json'))['evidence'][0]['json'];G=[tuple(p) for p in e['global']];m=e['matching_points']
parts=[]
for sc in sorted(e['scans'],key=lambda s:s['id']):
    res=[]
    for perm in itertools.permutations(range(3)):
        for sg in itertools.product((1,-1),repeat=3):
            cnt=Counter()
            for l in sc['points']:
                r=tuple(sg[i]*l[perm[i]] for i in range(3))
                for g in G: cnt[(g[0]-r[0],g[1]-r[1],g[2]-r[2])]+=1
            t,c=cnt.most_common(1)[0]
            if c>=m: res.append((c,perm,sg,t))
    print(sc['id'],len(sc['points']),res)
    assert len(res)==1
    c,perm,sg,t=res[0]
    parts.append('%s:%s'%(sc['id'],','.join(map(str,[*perm,*sg,*t]))))
ans=';'.join(parts);print(ans);open('ans/12.txt','w').write(ans)
