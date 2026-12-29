from lib import *
def log():
    H=load(4,1,'headers.json');off={}
    for m in('amber','obsidian'):off[m]=Counter(c['raw']-c['trusted'] for c in H['clock_calibration'] if c['medium']==m).most_common(1)[0][0]
    fr={m:[(f['raw_time']-off[m],f['fragment']) for f in load(4,1,m+'.json')['fragments']] for m in off};ok={}
    for h in H['headers']:
        A={f for t,f in fr['amber'] if abs(t-h['time'])<=2};B={f for t,f in fr['obsidian'] if abs(t-h['time'])<=2}
        for a in A:
            for b in B:
                if sha('%s|%d|%d|%s|%s'%(h['id'],h['sequence'],h['time'],a+b,h['parent']))==h['digest']:ok[h['digest']]=(h,a+b)
    print('valid',len(ok));d=H['terminal'];ch=[]
    while d!=H['genesis']:h,p=ok[d];ch.append((h,p));d=h['parent']
    ch=ch[::-1];assert [h['sequence'] for h,_ in ch]==list(range(42))
    return ','.join(h['id'] for h,_ in ch)+'|'+sha(''.join(p for _,p in ch))
def net():
    j=load(4,2,'network.json');n=25;perm=[]
    votes=[Counter() for _ in range(n)]
    for c,e in ((x[0],x[1]) for x in j['label_calibration']):
        for s,v in enumerate(e):votes[s][c.index(v) if v in c else -1]+=1
    perm=[v.most_common(1)[0][0] for v in votes];print([v.most_common(2) for v in votes][:4]);assert sorted(perm)==list(range(n))
    A=[t['probe'] for t in j['probe_tests']];adj=[None]*n;q=1000003
    for s in range(n):
        x=ransac(A,[t['measured'][s] for t in j['probe_tests']],q,75-j['max_corrupt_per_channel']);assert set(x)<= {0,1};adj[perm[s]]=x
    assert all(adj[a][b]==adj[b][a] for a in range(n) for b in range(n)) and not any(adj[a][a] for a in range(n))
    N=j['nodes'];return ','.join(N[a]+'>'+N[b] for a in range(n) for b in range(a+1,n) if adj[a][b])+'|'+','.join(map(str,perm))
save(4,[log(),net()])
