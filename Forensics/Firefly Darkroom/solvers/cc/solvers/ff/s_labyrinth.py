import heapq
MV={'D':(1,0),'L':(0,-1),'R':(0,1),'U':(-1,0)}
def solve(d):
    rows=d['rows']; H=len(rows); W=len(rows[0]); T=d['time_limit']
    for r in range(H):
        for c in range(W):
            if rows[r][c]=='S': S=(r,c)
    def step(st,t,mv):
        r,c,picked,doors,bits=st
        if mv=='W': return st,1
        dr,dc=MV[mv]; nr,nc=r+dr,c+dc
        if not(0<=nr<H and 0<=nc<W): return None
        ch=rows[nr][nc]
        if ch=='#': return None
        cost=3 if ch=='~' else 1; arr=t+cost
        if ch in 'abc': picked|=1<<('abc'.index(ch))
        elif ch in 'ABC':
            i='ABC'.index(ch)
            if not (doors>>i)&1:
                if not (picked>>i)&1: return None
                doors|=1<<i
        elif ch in '1234': bits^=1<<(int(ch)-1)
        elif ch=='!':
            if bits!=15: return None
        elif ch=='%':
            if (bits&5)!=5: return None
        elif ch=='?':
            if arr%5 not in (0,1): return None
        elif ch=='X':
            if picked!=7 or doors!=7 or bits!=15: return None
        return (nr,nc,picked,doors,bits),cost
    start=((S[0],S[1],0,0,0),0)
    key=lambda st,t:(st,t%5)
    dist={key(*start):0}; pq=[(0,start[0])]; states={key(*start):start[0]}
    goals=[]
    while pq:
        t,st=heapq.heappop(pq)
        if dist.get(key(st,t))!=t: continue
        if t>T: break
        if rows[st[0]][st[1]]=='X': goals.append((t,st)); 
        for mv in 'DLRUW':
            res=step(st,t,mv)
            if res is None: continue
            st2,cst=res; t2=t+cst
            if t2>T: continue
            k=key(st2,t2)
            if k not in dist or t2<dist[k]:
                dist[k]=t2; states[k]=st2; heapq.heappush(pq,(t2,st2))
    best=min(t for t,_ in goals); print('min time',best)
    goalk={key(st,t) for t,st in goals if t==best}
    # optimal edges
    opt={}
    for k,t in dist.items():
        st=states[k]
        for mv in 'DLRUW':
            res=step(st,t,mv)
            if res is None: continue
            st2,cst=res; k2=key(st2,t+cst)
            if k2 in dist and dist[k2]==t+cst: opt.setdefault(k,[]).append((mv,k2))
    # backward mark states that reach goal along optimal edges
    good=set(goalk)
    for k in sorted(dist,key=lambda k:-dist[k]):
        if k in good: continue
        if any(k2 in good for mv,k2 in opt.get(k,[])): good.add(k)
    k0=key(*start); assert k0 in good
    cur={k0}; path=''
    while not (cur & goalk and dist[next(iter(cur&goalk))]==best):
        for mv in 'DLRUW':
            nxt={k2 for k in cur for m,k2 in opt.get(k,[]) if m==mv and k2 in good}
            if nxt: path+=mv; cur=nxt; break
        else: raise Exception('stuck')
    return '%d|%s'%(best,path)
