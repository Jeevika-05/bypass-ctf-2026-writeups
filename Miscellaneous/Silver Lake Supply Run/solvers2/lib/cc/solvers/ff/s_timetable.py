import heapq
def solve(d):
    g=d['gate-experiments.json']; n=d['network.json']
    lo,hi=g['period_range']; sch={}
    for gt in g['gates']:
        res=[]
        for p in range(lo,hi+1):
            for a in range(p):
                for s in range(1,p):
                    res.append((sum((((t-a)%p)<s)!=bool(v) for t,v in gt['observations']),p,a,s))
        res.sort()
        # one behaviour may have several (p,a,s) encodings; require a unique best
        assert res[0][0]<res[1][0],(gt['gate'],res[:3])
        print(' ',gt['gate'],res[0],res[1][0]); sch[gt['gate']]=res[0][1:]
    cps=n['checkpoints']; start=n['nodes'][0]; end=n['nodes'][-1]
    adj={}
    for e in n['edges']: adj.setdefault(e[1],[]).append(e)
    def run(first_listed):
        def beats(a,b):  # path a decisively not after path b
            if a==b: return True
            for x,y in zip(a,b):
                if x!=y: return x<y
            return False
        best={}; h=[(0,0,(start,),'',0,0,start,None,0,0,None)]
        while h:
            c,t,path,vid,en,rk,u,col,cm,cpm,grant=heapq.heappop(h)
            if u==end and cpm==3 and cm==15 and vid: return c,t,path,vid
            key=(u,col,cm,cpm,bool(vid),grant)
            L=best.setdefault(key,[])
            if any(c2<=c and t2<=t and e2<=en and r2<=rk and (c2<c or (beats(p2,path) and v2<=vid)) for c2,t2,e2,r2,p2,v2 in L): continue
            L.append((c,t,en,rk,path,vid))
            for eid,o,v,toll,dur,eng,risk,color,gate in adj.get(u,[]):
                p,a,s=sch[gate]; dep=t
                while (dep-a)%p>=s: dep+=1
                nt=dep+dur; ne=en+eng; nr=rk+risk
                if nt>n['deadline'] or ne>n['energy'] or nr>n['risk']: continue
                fee=n['change_fee'] if col is not None and color!=col else 0
                ncp=cpm; ng=grant
                for i,cp in enumerate(cps):
                    if v==cp:
                        ncp|=1<<i
                        if ng is None and (not first_listed or i==0): ng=1
                opts=[(toll,vid)]
                if grant and not vid and color==n['permit_color']: opts.append((max(0,toll-n['permit_discount']),eid))
                for tl,nv in opts:
                    heapq.heappush(h,(c+tl+fee,nt,path+(v,),nv,ne,nr,v,color,cm|(1<<color),ncp,ng))
    A=run(True); B=run(False); print(' listed-first',A); print(' visited-first',B)
    c,t,path,vid=A
    tags=';'.join('%s:%d,%d,%d'%((k,)+sch[k]) for k in sorted(sch))
    return tags+'|'+'>'.join(path)+'|%s|%d|%d'%(vid,c,t)
