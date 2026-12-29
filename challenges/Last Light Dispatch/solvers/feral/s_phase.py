from collections import Counter
def solve(d):
    p=d['modulus']; nodes=d['nodes']; n=len(nodes); idx={v:i for i,v in enumerate(nodes)}
    D={}  # D[(a,b)] = phase[b]-phase[a]
    for r in d['readings']:
        a,b=idx[r['a']],idx[r['b']]; D[(a,b)]=r['delta']%p; D[(b,a)]=(-r['delta'])%p
    a0=idx[d['anchor'][0]]; ph={a0:d['anchor'][1]}
    for v in range(n):
        if v==a0: continue
        c=Counter()
        c[(ph[a0]+D[(a0,v)])%p]+=1
        for u in range(n):
            if u in (a0,v): continue
            c[(ph[a0]+D[(a0,u)]+D[(u,v)])%p]+=1
        (val,cnt),(_,cnt2)=c.most_common(2)
        ph[v]=val
    bad=sorted(r['id'] for r in d['readings'] if (ph[idx[r['b']]]-ph[idx[r['a']]])%p!=r['delta']%p)
    print('bad',len(bad),'faults',d['faults'])
    return ','.join(str(ph[i]) for i in range(n))+'|'+','.join(bad)
