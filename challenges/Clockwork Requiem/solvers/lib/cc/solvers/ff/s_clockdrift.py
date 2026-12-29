from collections import defaultdict
def solve(d):
    devs=sorted({c['device'] for c in d['calibration']}); par={}
    f=lambda t,g,b,p: g*t+b+t//p
    for dv in devs:
        pts=[(c['reference'],c['raw']) for c in d['calibration'] if c['device']==dv]; best=None
        for g in d['gain_options']:
            for p in range(d['step_period_bounds'][0],d['step_period_bounds'][1]+1):
                cnt={}
                for t,r in pts:
                    b=r-g*t-t//p; cnt[b]=cnt.get(b,0)+1
                for b,c in cnt.items():
                    if d['bias_bounds'][0]<=b<=d['bias_bounds'][1] and (best is None or c>best[0]): best=(c,g,b,p)
        print(dv,best,len(pts)); assert best[0]==len(pts)-d['bad_per_device']
        par[dv]=best[1:]
    ev=[]
    for e in d['events']:
        g,b,p=par[e['device']]
        # invert: find t with f(t)=raw
        lo,hi=0,10**7
        while lo<hi:
            m=(lo+hi)//2
            if f(m,g,b,p)<e['raw']: lo=m+1
            else: hi=m
        assert f(lo,g,b,p)==e['raw'],e
        ev.append((lo,e['id']))
    ev.sort(); assert len({t for t,_ in ev})==len(ev)
    return ','.join(i for _,i in ev)+'|'+';'.join('%s:%d,%d,%d'%(dv,*par[dv]) for dv in devs)
