import json,itertools
from ortools.sat.python import cp_model
from collections import defaultdict
D='work/rec/01/'
def nonogram():
    j=json.load(open(D+'1/damaged-clues.json'));n=j['size'];m=cp_model.CpModel()
    x=[[m.new_bool_var('') for _ in range(n)] for _ in range(n)]
    def line(cells,c):
        m.add(sum(cells)==c['total']);st=[]
        prev=None;k=len(c['runs']);cover=[[] for _ in range(n)]
        for r in c['runs']:
            L=[r] if r else list(range(1,n+1));opts=[]
            s=m.new_int_var(0,n,'');e=m.new_int_var(0,n,'')
            for l in L:
                for p in range(0,n-l+1):
                    b=m.new_bool_var('');opts.append(b)
                    m.add(s==p).only_enforce_if(b);m.add(e==p+l).only_enforce_if(b)
                    for q in range(p,p+l):cover[q].append(b)
            m.add_exactly_one(opts)
            if prev is not None:m.add(s>=prev+1)
            prev=e
        for q in range(n):m.add(sum(cover[q])==cells[q])
    for i in range(n):line(x[i],j['rows'][i]);line([x[r][i] for r in range(n)],j['columns'][i])
    h=n//2
    for q,(a,b) in zip(j['quadrants'],((0,0),(0,h),(h,0),(h,h))):m.add(sum(x[a+r][b+c] for r in range(h) for c in range(h))==q)
    m.add(sum(x[i][i] for i in range(n))==j['diagonals'][0]);m.add(sum(x[i][n-1-i] for i in range(n))==j['diagonals'][1])
    s=cp_model.CpSolver();s.parameters.num_workers=16
    assert s.solve(m) in(2,4),'infeasible'
    v=[[s.value(c) for c in r] for r in x]
    m.add(sum(x[r][c] if v[r][c] else 1-x[r][c] for r in range(n) for c in range(n))<=n*n-1)
    print('second solution?',s.status_name(s.solve(m)))
    for r in v:print(''.join('#' if c else '.' for c in r))
    return ''.join(str(c) for r in v for c in r)
def route():
    G=json.load(open(D+'2/gate-experiments.json'));N=json.load(open(D+'2/network.json'));sch={}
    lo,hi=G['period_range']
    for g in G['gates']:
        fit=[(p,a,s) for p in range(lo,hi+1) for a in range(p) for s in range(1,p) if sum((((t-a)%p<s)!=bool(o)) for t,o in g['observations'])==g['faults']]
        print(g['gate'],fit);assert len(fit)==1;sch[g['gate']]=fit[0]
    out=defaultdict(list)
    for e in N['edges']:out[e[1]].append(e)
    c1,c2=N['checkpoints'];S,T=N['nodes'][0],N['nodes'][-1]
    lab=defaultdict(list);stack=[(0,0,0,0,(S,),'',S,-1,0,0)]
    best=None;frontier=defaultdict(list)
    import heapq
    hq=[(0,0,(S,),'',0,0,S,-1,0,0)]
    while hq:
        cost,t,path,v,en,ri,u,col,mask,cp=heapq.heappop(hq)
        if u==T:
            if mask==15 and cp==3 and v:
                if best is None or (cost,t,path,v)<best:best=(cost,t,path,v)
            continue
        if best and cost>best[0]:break
        key=(u,col,mask,cp,bool(v));F=frontier[key]
        if any(a[0]<=cost and a[1]<=t and a[2]<=en and a[3]<=ri and (a[0]<cost or (a[4],a[5])<=(path,v)) for a in F):continue
        F.append((cost,t,en,ri,path,v))
        for id_,_,w,toll,d,e,r,c,g in out[u]:
            if w in path:continue
            p,a,s=sch[g];tt=t
            while (tt-a)%p>=s:tt+=1
            tt+=d
            if tt>N['deadline'] or en+e>N['energy'] or ri+r>N['risk']:continue
            ncp=cp|(1 if w==c1 else 0)|(2 if w==c2 else 0);fee=N['change_fee'] if col not in(-1,c) else 0
            heapq.heappush(hq,(cost+toll+fee,tt,path+(w,),v,en+e,ri+r,w,c,mask|1<<c,ncp))
            if cp&1 and not v and c==N['permit_color']:
                heapq.heappush(hq,(cost+max(0,toll-N['permit_discount'])+fee,tt,path+(w,),id_,en+e,ri+r,w,c,mask|1<<c,ncp))
    print(best);cost,t,path,v=best
    return ';'.join('%s:%d,%d,%d'%(g,*sch[g]) for g in sorted(sch))+'|'+'>'.join(path)+'|%s|%d|%d'%(v,cost,t)
if __name__=='__main__':
    a=nonogram();b=route();print(b);open('answers/01.txt','w',newline='').write(a+'\n'+b)
