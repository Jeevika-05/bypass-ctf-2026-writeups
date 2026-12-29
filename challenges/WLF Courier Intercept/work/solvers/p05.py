import json
e=json.load(open('page05.json'))['evidence'][0]['json']
cal={}
for c in e['calibration']: cal.setdefault(c['device'],[]).append((c['reference'],c['raw']))
par={}
for d in sorted(cal):
    sols=[]
    for g in e['gain_options']:
        for p in range(e['step_period_bounds'][0],e['step_period_bounds'][1]+1):
            for b in range(e['bias_bounds'][0],e['bias_bounds'][1]+1):
                m=sum(g*t+b+t//p==r for t,r in cal[d])
                if m>=len(cal[d])-e['bad_per_device']: sols.append((m,g,b,p))
    print(d,sols); assert len(sols)==1
    par[d]=sols[0][1:]
def inv(raw,g,b,p):
    lo,hi=0,10**7
    while lo<hi:
        m=(lo+hi)//2
        if g*m+b+m//p>=raw: hi=m
        else: lo=m+1
    assert g*lo+b+lo//p==raw,(raw,)
    return lo
ev=[(inv(x['raw'],*par[x['device']]),x['id']) for x in e['events']]
assert len({t for t,_ in ev})==len(ev)
ev.sort()
ans=','.join(i for _,i in ev)+'|'+';'.join('%s:%d,%d,%d'%(d,*par[d]) for d in sorted(par))
print(ans); open('ans/5.txt','w').write(ans)
