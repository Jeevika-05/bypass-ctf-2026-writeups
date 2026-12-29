from lib import *
def clocks():
    j=load(15,1,'clock-register.json');cal=defaultdict(list)
    for c in j['calibration']:cal[c['device']].append((c['reference'],c['raw']))
    P={}
    for d,L in sorted(cal.items()):
        t=np.array([a for a,_ in L]);r=np.array([b for _,b in L]);best=[]
        for g in j['gain_options']:
            for p in range(j['step_period_bounds'][0],j['step_period_bounds'][1]+1):
                res=r-g*t-t//p
                for b,c in Counter(res.tolist()).most_common(3):
                    if c>=len(L)-j['bad_per_device'] and j['bias_bounds'][0]<=b<=j['bias_bounds'][1]:best.append((g,b,p))
        assert len(best)==1,(d,best);P[d]=best[0]
    ev=[]
    for e in j['events']:
        g,b,p=P[e['device']];t0=(e['raw']-b)*p//(g*p+1)
        ts=[t for t in range(t0-5,t0+6) if g*t+b+t//p==e['raw']];assert len(ts)==1;ev.append((ts[0],e['id']))
    return ','.join(i for _,i in sorted(ev))+'|'+';'.join('%s:%d,%d,%d'%(d,*P[d]) for d in sorted(P))
def bus():
    j=load(15,2);T={(s,o):(i,n) for s,i,o,n in j['probes']};s=0;out=[]
    for o in j['target']:i,s=T[s,o];out.append(i)
    return chk(j,''.join(map(str,out)))
save(15,[clocks(),bus()])
