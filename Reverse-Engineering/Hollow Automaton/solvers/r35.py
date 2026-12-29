from lib import *
import zlib
def sub():
    j=load(35,1);W=j['weights'];n=len(W)
    def half(R):
        L=[(0,0,0,())]
        for i in R:L+=[(c+1,s+W[i],q+(i+1)**3,t+(i,)) for c,s,q,t in L]
        return L
    d={(c,s,q):t for c,s,q,t in half(range(17))}
    sols=[d[k]+t for c,s,q,t in half(range(17,n)) if (k:=(15-c,j['sum']-s,j['check']-q)) in d]
    assert len(sols)==1;return chk(j,','.join(map(str,sols[0])))
def mealy():
    j=load(35,2,'compound-traces.json');R=load(35,2,'recording.json');S=j['states'];I=j['input_symbols'];T=j['traces']
    out=defaultdict(Counter);
    for t in T:out[t['start'],t['inputs'][0]][t['outputs'][0]]+=1
    O={k:v.most_common(1)[0][0] for k,v in out.items()};assert len(O)==44 and all(len(v)==1 for v in out.values())
    ev=defaultdict(list)
    for t in T:
        if len(t['inputs'])>1:ev[t['start'],t['inputs'][0]].append((t['inputs'][1],t['outputs'][1]))
    N={}
    for s in S:
        for a in I:
            sc=sorted(((sum(O[u,b]==y for b,y in ev[s,a]),u) for u in S),reverse=True);assert sc[0][0]>sc[1][0],(s,a,sc[:3]);N[s,a]=sc[0][1]
    good=0
    for t in T:
        u=t['start']
        for a in t['inputs']:u=N[u,a]
        good+=u==t['end']
    print('ends ok',good,len(T))
    s=R['initial'];inp=''
    for y in R['encoded']:
        a=[a for a in I if O[s,a]==y];assert len(a)==1;inp+=a[0];s=N[s,a[0]]
    assert s==R['terminal'] and zlib.crc32(inp.encode())==R['crc32']
    return inp+'|'+sha('\n'.join('%s,%s,%d,%s'%(s,a,O[s,a],N[s,a]) for s in S for a in I))
save(35,[sub(),mealy()])
