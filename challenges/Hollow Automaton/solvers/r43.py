from lib import *
def hmm():
    j=load(43,1,'automaton.json');S=j['states'];T=j['transition_cost'];E=j['emission_cost'];O=j['observations'];n=len(S)
    d=[(E[O[-1]][0]*0 if s!=j['terminal'] else E[s][O[-1]],S[s]) if s==j['terminal'] else None for s in range(n)]
    for o in O[-2::-1]:
        d=[min((E[s][o]+T[s][u]+d[u][0],S[s]+d[u][1]) for u in range(n) if d[u]) for s in range(n)]
    c,p=min((T[j['start']][s]+d[s][0],d[s][1]) for s in range(n));return '%d|%s'%(c,p)
def loom():
    j=load(43,2,'loom.json');w=j['width'];M=(1<<w)-1
    rl=lambda x,k:((x<<k)|(x>>(w-k)))&M if k else x
    def F(x,r):
        l=rl(x,1);rr=rl(x,w-1);o=0
        for i in range(8):
            if r>>i&1:o|=(l if i&4 else ~l)&(x if i&2 else ~x)&(rr if i&1 else ~rr)
        return o&M
    sols=[]
    for r in range(256):
        rot=set(range(w))
        for c in j['calibration']:
            a,b=c['initial']
            for _ in range(c['steps']):a,b=b,a^F(b,r)
            rot={k for k in rot if [rl(a,k),rl(b,k)]==c['exported']}
            if not rot:break
        sols+=[(r,k) for k in rot]
    assert len(sols)==1,sols;r,k=sols[0];a,b=[rl(v,(w-k)%w) for v in j['exported_terminal']]
    for _ in range(j['main_steps']):a,b=b^F(a,r),a
    return '%d,%d,%d,%d'%(r,k,a,b)
save(43,[hmm(),loom()])
