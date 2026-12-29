import itertools, hashlib
from collections import Counter
def solve(files):
    cap={r['channel']:r['captured'] for r in files['captures.json']['records']}; cal=files['channel-calibration.json']['channels']
    lim=1<<files['captures.json']['bit_limit']; sha=files['captures.json']['sha256']
    res={}
    for ch in cal:
        p=ch['modulus']; tv=ch['test_vectors']; best=None
        for (x1,y1),(x2,y2) in itertools.combinations(tv,2):
            if (x1-x2)%p==0: continue
            g=(y1-y2)*pow(x1-x2,-1,p)%p
            if g==0: continue
            b=(y1-g*x1)%p; inl=sum((g*x+b)%p==y for x,y in tv)
            if best is None or inl>best[0]: best=(inl,g,b)
        assert best[0]==len(tv)-2,(ch['channel'],best)
        g,b=best[1:]; res[ch['channel']]=(p,(cap[ch['channel']]-b)*pow(g,-1,p)%p)
    names=sorted(res)
    for bad in itertools.combinations(names,5):
        use=[n for n in names if n not in bad]; x,m=0,1
        for n in use:
            p,r=res[n]; k=((r-x)*pow(m,-1,p))%p; x+=m*k; m*=p
        if x<lim and hashlib.sha256(x.to_bytes(19,'big')).hexdigest()==sha:
            return '%d|%s'%(x,','.join(bad))
    raise Exception('none')
