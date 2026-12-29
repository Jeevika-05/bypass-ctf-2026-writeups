from collections import defaultdict, Counter
def rnd(n,d,a): return (2*n*a+d)//(2*d)
def solve(files):
    bal=files['balances.json']; clr=files['clearing.json']; mer=files['merchant.json']
    off={}
    for t in sorted({c['terminal'] for c in clr['clock_calibration']}):
        c=Counter(x['raw']-x['trusted'] for x in clr['clock_calibration'] if x['terminal']==t); off[t],cnt=c.most_common(1)[0]; assert cnt>=5
    def dd(lst):
        seen={}; out=[]
        for r in lst:
            if r['id'] in seen: assert seen[r['id']]==r; continue
            seen[r['id']]=r; out.append(r)
        return out
    pay=dd(mer['events']); ref=dd(mer['refunds']); cr=dd(clr['credits']); print(len(pay),len(ref),len(cr))
    rates=clr['rates']; groups=defaultdict(list)
    for i,p in enumerate(pay): groups[(p['terminal'],p['auth'],p['rate'],rnd(*rates[p['rate']],p['minor']))].append((p['time'],i,p))
    cg=defaultdict(list)
    for c in cr: cg[(c['terminal'],c['auth'],c['rate'],c['settled_minor'])].append((c['raw_time']-off[c['terminal']],c))
    dest={}
    for k,pl in groups.items():
        cl=sorted(cg.get(k,[]),key=lambda x:x[0]); pl.sort(key=lambda x:(x[0],x[1]))
        assert len(pl)==len(cl),(k,len(pl),len(cl))
        for (pt,_,p),(ct,c) in zip(pl,cl):
            assert ct in (pt,pt+1),(pt,ct); dest[p['id']]=c['destination']
    comp=dict(bal['opening']); pm={p['id']:p for p in pay}
    for p in pay:
        comp[p['source']]-=p['minor']; comp[dest[p['id']]]+=rnd(*rates[p['rate']],p['minor'])
    for r in ref:
        p=pm[r['payment']]; comp[p['source']]+=r['minor']; comp[dest[p['id']]]-=rnd(*rates[p['rate']],r['minor'])
    diff={a:bal['reported_close'][a]-comp[a] for a in comp if bal['reported_close'][a]!=comp[a]}
    print(len(diff)); assert len(diff)==11
    return ','.join('%s:%d'%(a,diff[a]) for a in sorted(diff))
