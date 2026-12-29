import json,hashlib
from collections import defaultdict,Counter
D='work/rec/02/'
def ledger():
    b=json.load(open(D+'1/balances.json'));cl=json.load(open(D+'1/clearing.json'));me=json.load(open(D+'1/merchant.json'))
    dd=lambda L:list({x['id']:x for x in L}.values())
    ev,ref,cr=dd(me['events']),dd(me['refunds']),dd(cl['credits']);print(len(ev),len(ref),len(cr))
    off=defaultdict(Counter)
    for c in cl['clock_calibration']:off[c['terminal']][c['raw']-c['trusted']]+=1
    print(off.values());off={k:v.most_common(1)[0][0] for k,v in off.items()}
    conv=lambda m,r:(2*cl['rates'][r][0]*m+cl['rates'][r][1])//(2*cl['rates'][r][1])
    P=defaultdict(list);C=defaultdict(list)
    for e in ev:P[e['terminal'],e['auth'],e['rate'],conv(e['minor'],e['rate'])].append(e)
    for c in cr:C[c['terminal'],c['auth'],c['rate'],c['settled_minor']].append((c['raw_time']-off[c['terminal']],c))
    assert set(P)==set(C);bal=dict(b['opening']);dest={}
    for k in P:
        p=sorted(P[k],key=lambda e:e['time']);c=sorted(C[k],key=lambda x:x[0]);assert len(p)==len(c)
        for e,(t,x) in zip(p,c):
            assert t-e['time'] in(0,1),(e,t,x)
            dest[e['id']]=(e,x['destination']);bal[e['source']]-=e['minor'];bal[x['destination']]+=x['settled_minor']
    for r in ref:
        e,d=dest[r['payment']];bal[e['source']]+=r['minor'];bal[d]-=conv(r['minor'],e['rate'])
    o=[(a,b['reported_close'][a]-bal[a]) for a in sorted(bal) if b['reported_close'][a]!=bal[a]]
    print(len(o));assert len(o)==11
    return ','.join('%s:%d'%x for x in o)
def expo():
    j=json.load(open(D+'2/observations.json'));p=j['p'];ex=[]
    for g,y in j['calibration']:
        v=1
        for e in range(65536):
            if v==y:ex.append(e);break
            v=v*g%p
    s=''.join(chr(pow(c,pow(ex[i%8],-1,65536),p)) for i,c in enumerate(j['target']))
    print(ex,s);assert hashlib.sha256(s.encode()).hexdigest()==j['answer_sha256'];return s
a=[ledger(),expo()];print(a);open('answers/02.txt','w',newline='').write('\n'.join(a))
