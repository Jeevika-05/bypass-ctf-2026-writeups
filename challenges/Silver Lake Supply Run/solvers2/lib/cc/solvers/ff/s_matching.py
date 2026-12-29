from collections import Counter
def solve(files):
    L=files['left-register.json']['records']; R=files['right-register.json']; cal=R['calibration']; Rr=R['records']
    tr={}
    for j in range(5):
        best=None
        for i in range(5):
            for s in (1,-1):
                c=Counter(r[j]-s*l[i] for l,r in cal); o,cnt=c.most_common(1)[0]
                if best is None or cnt>best[0]: best=(cnt,i,s,o)
        tr[j]=best[1:]; print('right ch',j,'= %d*left[%d]+%d'%(best[2],best[1],best[3]),'votes',best[0],'/',len(cal))
    pairs=[]
    for l in L:
        mapped=[tr[j][1]*l['signature'][tr[j][0]]+tr[j][2] for j in range(5)]
        c=[r['id'] for r in Rr if sum(a==b for a,b in zip(mapped,r['signature']))>=4]
        assert len(c)==1,(l['id'],c)
        pairs.append('%s:%s'%(l['id'],c[0]))
    assert len({p.split(':')[1] for p in pairs})==len(pairs)
    return ','.join(sorted(pairs))
