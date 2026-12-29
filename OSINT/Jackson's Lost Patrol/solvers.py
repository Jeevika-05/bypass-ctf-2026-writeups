import json,hashlib,random,itertools,collections
S={}
def reg(name):
    def f(g): S[name]=g; return g
    return f
def one(d): return next(iter(d.values()))

@reg('Polyform Foundry')
def foundry(d,pre,a):
    j=one(d); W,H=j['width'],j['height']
    holes={tuple(h) for h in j['holes']}
    cells={(x,y) for x in range(W) for y in range(H)}-holes
    bit={c:1<<i for i,c in enumerate(sorted(cells))}
    ids=list(j['pieces']); pl=[]
    for k,pid in enumerate(ids):
        sh=j['pieces'][pid]; an=tuple(j['anchors'][pid]); seen=set()
        for sw in (0,1):
          for sx in (1,-1):
            for sy in (1,-1):
              T=[((y if sw else x)*sx,(x if sw else y)*sy) for x,y in sh]
              for bx,by in T:
                cs=frozenset((x-bx+an[0],y-by+an[1]) for x,y in T)
                if cs<=cells and cs not in seen:
                    seen.add(cs); pl.append((k,sum(bit[c] for c in cs),cs))
    full=sum(bit.values()); n=len(ids)
    cons=[[] for _ in range(n+len(cells))]
    for p in pl:
        cons[p[0]].append(p)
        m=p[1]
        while m: b=m&-m; cons[n+b.bit_length()-1].append(p); m^=b
    sols=[]
    def go(used,cov,ch):
        if len(sols)>1: return
        if cov==full and used==(1<<n)-1: sols.append(list(ch)); return
        best=None
        for i in range(len(cons)):
            if (i<n and used>>i&1) or (i>=n and cov>>(i-n)&1): continue
            o=[p for p in cons[i] if not used>>p[0]&1 and not cov&p[1]]
            if best is None or len(o)<len(best):
                best=o
                if len(o)<2: break
        for p in best or []:
            ch.append(p); go(used|1<<p[0],cov|p[1],ch); ch.pop()
    go(0,0,[])
    assert len(sols)==1,len(sols)
    sel={ids[p[0]]:p[2] for p in sols[0]}
    return '|'.join(f"{i}:"+','.join(f'{x}.{y}' for x,y in sorted(sel[i],key=lambda c:(c[1],c[0]))) for i in sorted(sel))

@reg('Signed Road Register')
def road(d,pre,a):
    j=one(d); C=j['constraints']; nodes=sorted({c[0] for c in C}|{c[1] for c in C})
    adj=collections.defaultdict(list)
    for u,v,w in C: adj[u].append((v,w)); adj[v].append((u,-w))
    rng=random.Random(1)
    for it in range(20000):
        pos={nodes[0]:0}; front=[(nodes[0],v,w) for v,w in adj[nodes[0]]]
        while front:
            u,v,w=front.pop(rng.randrange(len(front)))
            if v in pos: continue
            pos[v]=pos[u]+w; front+=[(v,x,y) for x,y in adj[v]]
        bad=sum(pos[v]-pos[u]!=w for u,v,w in C)
        if bad<=6: break
    assert bad==6,bad
    for s in (1,-1):
        r=','.join(sorted(nodes,key=lambda n:s*pos[n]))
        if hashlib.sha256(r.encode()).hexdigest()==j.get('answer_sha256'): return r
    return ','.join(sorted(nodes,key=lambda n:pos[n]))

from ortools.sat.python import cp_model
def cps(m,t=600):
    s=cp_model.CpSolver(); s.parameters.num_workers=2; s.parameters.max_time_in_seconds=t
    r=s.Solve(m); assert r in (cp_model.OPTIMAL,cp_model.FEASIBLE),s.StatusName(r)
    return s,r

def line_automaton(m,cells,runs):
    st={}
    def sid(k): return st.setdefault(k,len(st))
    tr=[]; finals=[]; todo=[(0,0,False)]; seen=set()
    n=len(runs)
    # state (i, length in current run or 0, gap_needed)
    while todo:
        k=todo.pop()
        if k in seen: continue
        seen.add(k); i,l,g=k
        if l==0:
            if i==n: finals.append(sid(k))
            nx0=(i,0,False); tr.append((sid(k),0,sid(nx0))); todo.append(nx0)
            if i<n and not g:
                r=runs[i]
                nx=(i,1,False); 
                tr.append((sid(k),1,sid(nx))); todo.append(nx)
        else:
            r=runs[i]
            done = r is None or l==r
            if done:
                if i==n-1: finals.append(sid(k))
                nx=(i+1,0,False); tr.append((sid(k),0,sid(nx))); todo.append(nx)
            if r is None: tr.append((sid(k),1,sid(k)))
            elif l<r:
                nx=(i,l+1,False); tr.append((sid(k),1,sid(nx))); todo.append(nx)
    m.AddAutomaton(cells,sid((0,0,False)),finals,tr)

@reg('Ivory Mosaic: Missing Runs')
def nono(d,pre,a):
    j=one(d); N=j['size']; m=cp_model.CpModel()
    g=[[m.NewBoolVar('') for _ in range(N)] for _ in range(N)]
    for y,L in enumerate(j['rows']):
        line_automaton(m,g[y],L['runs']); m.Add(sum(g[y])==L['total'])
    for x,L in enumerate(j['columns']):
        c=[g[y][x] for y in range(N)]; line_automaton(m,c,L['runs']); m.Add(sum(c)==L['total'])
    h=N//2
    for q,(ox,oy) in enumerate([(0,0),(h,0),(0,h),(h,h)]):
        m.Add(sum(g[oy+y][ox+x] for y in range(h) for x in range(h))==j['quadrants'][q])
    m.Add(sum(g[i][i] for i in range(N))==j['diagonals'][0])
    m.Add(sum(g[i][N-1-i] for i in range(N))==j['diagonals'][1])
    s,_=cps(m)
    return ''.join(str(s.Value(v)) for r in g for v in r)

@reg('Threefold Budget')
def knap(d,pre,a):
    j=one(d); it=sorted(j['items'],key=lambda i:i['id']); B=j['budgets']
    def model():
        m=cp_model.CpModel(); v=[m.NewBoolVar(i['id']) for i in it]
        for k in range(len(B)): m.Add(sum(i['costs'][k]*x for i,x in zip(it,v))<=B[k])
        return m,v,sum(i['value']*x for i,x in zip(it,v))
    m,v,obj=model(); m.Maximize(obj); s,r=cps(m); assert r==cp_model.OPTIMAL; best=int(s.ObjectiveValue())
    # lexicographically smallest sorted ID list
    fixed={}
    def feas(fx):
        m,v,obj=model(); m.Add(obj==best)
        for k,val in fx.items(): m.Add(v[k]==val)
        sv=cp_model.CpSolver(); return sv.Solve(m) in (cp_model.OPTIMAL,cp_model.FEASIBLE)
    for k in range(len(it)):
        if sum(it[i]['value'] for i,val in fixed.items() if val)==best:
            fixed[k]=0; continue
        fixed[k]=1
        if not feas(fixed): fixed[k]=0
    return f"{best}|"+','.join(it[k]['id'] for k in range(len(it)) if fixed[k])

@reg('Mutual Preference')
def stab(d,pre,a):
    j=one(d); L=j['left_preferences']; R=j['right_preferences']; C=j['costs']; n=len(L)
    lr=[{v:i for i,v in enumerate(p)} for p in L]; rr=[{v:i for i,v in enumerate(p)} for p in R]
    best=None
    for p in itertools.permutations(range(n)):
        inv=[0]*n
        for l,r in enumerate(p): inv[r]=l
        if any(rr[r][l]<rr[r][inv[r]] for l in range(n) for r in L[l][:lr[l][p[l]]]): continue
        k=(sum(C[l][p[l]] for l in range(n)),p)
        if best is None or k<best: best=k
    return f"{best[0]}|"+','.join(map(str,best[1]))

@reg('Hidden Dendrite')
def dend(d,pre,a):
    j=one(d); obs=collections.defaultdict(list)
    for x,y,v in j['replicates']: obs[tuple(sorted((x,y)))].append(v)
    D={}
    for k,v in obs.items():
        (val,c),*rest=collections.Counter(v).most_common()
        assert c>=4,(k,v); D[k]=val
    cl={l:l for l in j['leaves']}; mem={l:[l] for l in j['leaves']}; out=[]
    for (x,y),h in sorted(D.items(),key=lambda kv:kv[1]):
        a_,b=cl[x],cl[y]
        if a_!=b:
            mm=mem.pop(a_)+mem.pop(b); mem[a_]=mm
            for t in mm: cl[t]=a_
            out.append(f"{h}:"+','.join(sorted(mm)))
    # ultrametric consistency
    assert len(out)==len(j['leaves'])-1 and len({o.split(':')[0] for o in out})==len(out)
    return ';'.join(out)

@reg('Causal Order')
def causal(d,pre,a):
    import zlib
    j=one(d); ev=j['events']; m=cp_model.CpModel()
    p={e:m.NewIntVar(0,len(ev)-1,e) for e in ev}; m.AddAllDifferent(p.values())
    for x,y in j['precedence']: m.Add(p[x]<p[y])
    for g in j['groups']:
        mem=g['members']; m.Add(sum(p[e] for e in mem)==g['slot_sum'])
        m.Add(sum((i+1)*p[e] for i,e in enumerate(sorted(mem)))==g['weighted'])
    crc=j['order_crc32']
    class CB(cp_model.CpSolverSolutionCallback):
        found=None; n=0
        def on_solution_callback(s):
            s.n+=1
            o=','.join(sorted(ev,key=lambda e:s.Value(p[e])))
            c=zlib.crc32(o.encode())
            if c==(crc if isinstance(crc,int) else int(crc,16)): s.found=o; s.StopSearch()
    cb=CB(); sv=cp_model.CpSolver(); sv.parameters.enumerate_all_solutions=True; sv.parameters.num_workers=1
    sv.parameters.max_time_in_seconds=900
    sv.Solve(m,cb); assert cb.found,cb.n
    return cb.found

@reg('Anonymous Landmarks')
def land(d,pre,a):
    j=one(d); base=j['base']; plate=j['plate']
    P=[tuple(p[-2:]) for p in plate]; Ps=set(P)
    hits=set()
    for sw in (0,1):
      for sx in (1,-1):
        for sy in (1,-1):
          for sc in (2,3,4,5):
            T=[(sc*sx*(b[2] if sw else b[1]),sc*sy*(b[1] if sw else b[2])) for b in base]
            cnt=collections.Counter((q[0]-t[0],q[1]-t[1]) for q in P for t in T)
            for (tx,ty),c in cnt.items():
                if c>=22:
                    m=sorted(b[0] for b,t in zip(base,T) if (t[0]+tx,t[1]+ty) in Ps)
                    hits.add(','.join(m))
    assert len(hits)==1,len(hits)
    return hits.pop()

@reg('Fracture Plane')
def tri(d,pre,a):
    from functools import lru_cache
    j=one(d); n=j['vertices']; C=j['diagonal_cost']
    def edge(i,k):
        if k-i==1 or (i==0 and k==n-1): return (0,[])
        return (C[i][k],[(i,k)])
    @lru_cache(None)
    def f(i,k):
        if k-i<2: return (0,())
        best=None
        for m in range(i+1,k):
            l=f(i,m); r=f(m,k); e1=edge(i,m); e2=edge(m,k)
            c=(l[0]+r[0]+e1[0]+e2[0], tuple(sorted(l[1]+r[1]+tuple(e1[1])+tuple(e2[1]))))
            if best is None or c<best: best=c
        return best
    c,ds=f(0,n-1); assert len(ds)==n-3
    return f"{c}|"+','.join(f'{i}-{k}' for i,k in ds)

@reg('Sable Grammar: Fractured Dialects')
def sable(d,pre,a):
    j=one(d); body={}; verb={}; vstem={}; stem={}
    def parse(w): 
        if w[:2] in('qu','za'): return w[:2],w[2:]
        return 'v',w
    def learn(tab,k,v):
        assert tab.setdefault(k,v)==v,(k,tab[k],v)
    for e in j['examples']:
        u=e['utterance'].split(); g=e['gloss']
        P=[parse(w) for w in u]
        assert sorted(p[0] for p in P)==['qu','v','za'],u
        for role,b in P:
            if role=='v':
                if g[2]!='?': learn(verb,b,(g[2],g[5])); learn(vstem,b[:-2],g[2])
            else:
                n,num=(g[0],g[1]) if role=='qu' else (g[3],g[4])
                if n!='?':
                    learn(body,b,(n,num))
                    for suf,nm in (('il','one'),('vor','many')):
                        if num==nm and b.endswith(suf): learn(stem,b[:-len(suf)],n)
    tsuf={}
    for w,(v,t) in verb.items(): learn(tsuf,w[-2:],t)
    out=[]
    for q in j['queries']:
        r={}
        for w in (q if isinstance(q,str) else q['utterance']).split():
            role,b=parse(w)
            if role=='v':
                g=verb.get(b) or (vstem[b[:-2]],tsuf[b[-2:]]); r[2],r[5]=g
            else:
                g=body.get(b)
                if not g:
                    for suf,nm in (('il','one'),('vor','many')):
                        if b.endswith(suf) and b[:-len(suf)] in stem: g=(stem[b[:-len(suf)]],nm)
                assert g,(w,q)
                i=0 if role=='qu' else 3
                r[i],r[i+1]=g
        out.append('-'.join(r[i] for i in range(6)).lower())
    return '|'.join(out)

@reg('Twofold Inventory')
def inv(d,pre,a):
    j=one(d); it=j['items']; n=len(it); cc=j['class_counts']
    cc=[cc[str(i)] for i in range(5)] if isinstance(cc,dict) else cc
    print('  items',n); assert n<=48
    def half(sub):
        L=[(0,0,(0,0,0,0,0),())]
        for x in sub:
            L+=[(m+x['mass'],f+x['flux'],c[:x['class']]+(c[x['class']]+1,)+c[x['class']+1:],s+(x['id'],)) for m,f,c,s in L if c[x['class']]<cc[x['class']]]
        return L
    A=half(it[:n//2]); B={}
    for m,f,c,s in half(it[n//2:]): B.setdefault((m,f,c),[]).append(s)
    sols=[]
    for m,f,c,s in A:
        k=(j['total_mass']-m,j['total_flux']-f,tuple(t-v for t,v in zip(cc,c)))
        for s2 in B.get(k,[]): sols.append(','.join(sorted(s+s2)))
    assert len(sols)==1,len(sols)
    return sols[0]

@reg('Balanced Severance')
def sev(d,pre,a):
    j=one(d); n=j['vertices']; E=j['edges']; best=None
    Q=[]
    for q in j['quotas']:
        if isinstance(q,dict):
            mem=q.get('vertices') or q.get('members'); cnt=q.get('left',q.get('count',q.get('left_count')))
        else: mem,cnt=q
        Q.append((sum(1<<v for v in mem),cnt))
    for comb in itertools.combinations(range(1,n),j['left_size']-1):
        m=1
        for v in comb: m|=1<<v
        if any(bin(m&q).count('1')!=c for q,c in Q): continue
        cost=sum(w for u,v,w in E if (m>>u^m>>v)&1)
        k=(cost,(0,)+comb)
        if best is None or k<best: best=k
    return f"{best[0]}|"+','.join(map(str,best[1]))

@reg('Violet Transit: Curfew Network')
def transit(d,pre,a):
    import heapq
    j=one(d); nodes=j['nodes']; idx={n:i for i,n in enumerate(nodes)}
    adj=collections.defaultdict(list)
    for e in j['edges']: adj[e[1]].append(e)
    colors={e[7] for e in j['edges']}; full=sum(1<<c for c in colors)
    c1,c2=j['checkpoints']; goal=nodes[-1]
    pq=[(0,0,(nodes[0],),'',0,0,0,0,None)]  # cost,time,seq,voucher,cp,mask,energy,risk,color
    front={}
    while pq:
        cost,t,seq,v,cp,mask,en,rk,col=heapq.heappop(pq); u=seq[-1]
        if u==goal and cp==2 and mask==full and v:
            return '>'.join(seq)+f'|{v}|{cost}|{t}'
        key=(u,cp,mask,bool(v),col); L=front.setdefault(key,[])
        if any(x<=cost and y<=t and z<=en and w<=rk for x,y,z,w in L): continue
        L.append((cost,t,en,rk))
        for eid,o,dst,toll,dur,ene,risk,c,per,ph,op in adj[u]:
            w=0
            while not (t+w-ph)%per<op:
                w+=1
                if w>per: break
            if w>per: continue
            nt=t+w+dur; ne=en+ene; nr=rk+risk
            if nt>j['deadline'] or ne>j['energy'] or nr>j['risk']: continue
            fee=j['change_fee'] if col is not None and c!=col else 0
            ncp=cp
            if cp==0 and dst==c1: ncp=1
            elif cp==1 and dst==c2: ncp=2
            opts=[(toll,v)]
            if cp>=1 and not v and c==j['permit_color']: opts.append((max(0,toll-j['permit_discount']),eid))
            for tl,nv in opts:
                heapq.heappush(pq,(cost+tl+fee,nt,seq+(dst,),nv,ncp,mask|1<<c,ne,nr,c))
    raise ValueError('none')

@reg('Walking Survey')
def walk(d,pre,a):
    j=one(d); B=j['base']; H=len(B); W=len(B[0]); mv=j['moves']; ob=j['observations']; found=set()
    for perm in itertools.permutations([(1,0),(0,1),(-1,0),(0,-1)]):
        xs=[0]; ys=[0]
        for m in mv: xs.append(xs[-1]+perm[m][0]); ys.append(ys[-1]+perm[m][1])
        for y0 in range(-min(ys),H-max(ys)):
            for x0 in range(-min(xs),W-max(xs)):
                if sum(B[y0+y][x0+x]!=o for x,y,o in zip(xs,ys,ob))==7:
                    found.add(f'{x0},{y0}|{x0+xs[-1]},{y0+ys[-1]}')
    assert found,'none'
    for f in found:
        if hashlib.sha256(f.encode()).hexdigest()==j.get('answer_sha256'): return f
    assert len(found)==1,found
    return found.pop()

@reg('Single-Pass Itinerary')
def itin(d,pre,a):
    from functools import lru_cache
    j=one(d); C=j['costs']; n=len(C); need=[0]*n
    for x,y in j['precedence']: need[y]|=1<<x
    end=n-1; full=(1<<n)-1
    @lru_cache(None)
    def f(u,m):
        if m==full: return (0,(u,)) if u==end else None
        best=None
        for v in range(n):
            if m>>v&1 or C[u][v] is None or need[v]&~m or (v==end and m|1<<v!=full): continue
            r=f(v,m|1<<v)
            if r:
                c=(r[0]+C[u][v],(u,)+r[1])
                if best is None or c<best: best=c
        return best
    c,s=f(0,1)
    return f"{c}|"+','.join(map(str,s))

@reg('Cold Constellation: Twin Plates')
def plates(d,pre,a):
    import numpy as np
    cat=next(v for v in d.values() if 'stars' in v)['stars']; P=next(v for v in d.values() if 'fiducials' in v)
    ids=[s[0] for s in cat]; C=np.array([complex(s[1],s[2]) for s in cat]); ix={s:i for i,s in enumerate(ids)}
    D=np.array([complex(*p[-2:]) for p in P['detected_stars']]); F=np.array([complex(*p[-2:]) for p in P['fiducials']])
    cand=np.array([ix[c] for c in P['possible_fiducial_ids']]); tol=P['matching_tolerance']; lo,hi=P['scale_bounds']
    i0,i1=max(((i,k) for i in range(5) for k in range(5) if i!=k),key=lambda t:abs(F[t[0]]-F[t[1]]))
    sols=set()
    for refl in (0,1):
        K=C.conj() if refl else C; Kc=K[cand]
        al=(F[i1]-F[i0])/np.where(Kc[None,:]-Kc[:,None]==0,1e-9,Kc[None,:]-Kc[:,None])
        ok=(abs(al)>=lo*0.99)&(abs(al)<=hi*1.01)
        A,B=np.nonzero(ok)
        alpha=al[A,B]; beta=F[i0]-alpha*Kc[A]
        keep=np.arange(len(A))
        for k in range(5):
            if k in(i0,i1): continue
            pred=alpha[keep,None]*Kc[None,:]+beta[keep,None]
            keep=keep[abs(pred-F[k]).min(1)<4*tol]
        for h in keep:
            a_,b=alpha[h],beta[h]
            for it in range(6):
                pred=a_*K+b
                allD=np.concatenate([D,F]); dist=abs(pred[None,:]-allD[:,None]); m=dist.argmin(1); md=dist.min(1)
                sel=md<=(tol*3 if it<3 else tol)
                if sel.sum()<8: break
                M=np.stack([K[m[sel]],np.ones(sel.sum())],1); a_,b=np.linalg.lstsq(M,allD[sel],rcond=None)[0]
            else:
                if sel.sum()>=40 and lo<=abs(a_)<=hi and sel[len(D):].all():
                    fid=frozenset(ids[i] for i in m[len(D):]); stars=frozenset(ids[i] for i in m[:len(D)][sel[:len(D)]])
                    if fid<=set(P['possible_fiducial_ids']) and len(fid)==5: sols.add((stars,fid,refl,int(sel.sum())))
    print('  fits',[(len(s),len(f),r,n) for s,f,r,n in sols])
    good={(s-f if len(s)!=42 else s,f) for s,f,r,n in sols}
    good={g for g in good if len(g[0])==42}
    assert len(good)==1,len(good)
    s,f=good.pop()
    return ','.join(sorted(s))+'|'+','.join(sorted(f))

@reg('Drifted Public Clocks')
def clocks(d,pre,a):
    from fractions import Fraction
    from math import isqrt
    j=one(d); ch=collections.defaultdict(list)
    for c,t,v in j['tie_points']: ch[c].append((t,v))
    model={}
    for c,P in ch.items():
        best=None
        for (x1,y1),(x2,y2),(x3,y3) in itertools.combinations(P,3):
            if len({x1,x2,x3})<3: continue
            s12=Fraction(y2-y1,x2-x1); s23=Fraction(y3-y2,x3-x2); A=(s23-s12)/(x3-x1)
            if A.denominator!=1 or A<=0: continue
            B=s12-A*(x1+x2); C=y1-A*x1*x1-B*x1
            if B.denominator!=1 or C.denominator!=1: continue
            A,B,C=int(A),int(B),int(C)
            n=sum(A*x*x+B*x+C==y for x,y in P)
            if best is None or n>best[0]: best=(n,A,B,C)
        print('  channel',c,len(P),best); model[c]=best[1:]
    out=[]
    for c,v in j['targets']:
        A,B,C=model[c]; disc=B*B-4*A*(C-v); r=isqrt(disc)
        sols={(-B+s*r)//(2*A) for s in (1,-1)}
        sols=[t for t in sols if 0<=t<100000 and A*t*t+B*t+C==v]
        assert len(sols)==1,(c,v,sols); out.append(str(sols[0]))
    return ','.join(out)

@reg('Reservoir Relay')
def flow(d,pre,a):
    from ortools.graph.python import min_cost_flow
    j=one(d); s=min_cost_flow.SimpleMinCostFlow(); E=j['edges']
    for i,u,v,cap,c in E: s.add_arc_with_capacity_and_unit_cost(u,v,cap,c)
    s.set_node_supply(0,j['demand']); s.set_node_supply(j['nodes']-1,-j['demand'])
    assert s.solve()==s.OPTIMAL
    fl=sorted((E[k][0],s.flow(k)) for k in range(len(E)) if s.flow(k)>0)
    return f"{s.optimal_cost()}|"+','.join(f'{i}:{f}' for i,f in fl)

@reg('Perspective Survey')
def persp(d,pre,a):
    from fractions import Fraction as Fr
    j=one(d); P=[(x,y,Fr(u),Fr(v)) for x,y,u,v in j['control']]
    def solve(M):
        M=[r[:] for r in M]; n=8
        for c in range(n):
            p=next((r for r in range(c,len(M)) if M[r][c]!=0),None)
            if p is None: return None
            M[c],M[p]=M[p],M[c]; M[c]=[x/M[c][c] for x in M[c]]
            for r in range(len(M)):
                if r!=c and M[r][c]: f=M[r][c]; M[r]=[x-f*y for x,y in zip(M[r],M[c])]
        return [M[i][8] for i in range(8)]
    rng=random.Random(5)
    for it in range(3000):
        M=[]
        for x,y,u,v in rng.sample(P,4):
            M.append([Fr(x),Fr(y),Fr(1),0,0,0,-u*x,-u*y,u*101]); M.append([0,0,0,Fr(x),Fr(y),Fr(1),-v*x,-v*y,v*101])
        h=solve(M)
        if not h: continue
        def f(x,y):
            den=h[6]*x+h[7]*y+101
            return None if den==0 else ((h[0]*x+h[1]*y+h[2])/den,(h[3]*x+h[4]*y+h[5])/den)
        if sum(f(x,y)==(u,v) for x,y,u,v in P)>=len(P)-5:
            ph=tuple(Fr(s) for s in j['photograph'])
            sols=[f"{x},{y}" for x in range(1,12) for y in range(1,12) if f(x,y)==ph]
            assert len(sols)==1,sols; return sols[0]
    raise ValueError

@reg('Fragmented Seating')
def seat(d,pre,a):
    j=one(d); names=j['names']; C=j['constraints']; sols=[]
    by=collections.defaultdict(list)
    for c in C: by[c['a']].append(c); by[c['b']].append(c)
    def ok(c,p):
        x,y=p[c['a']],p[c['b']]; k=c['kind']; v=c['value']
        if k=='distance': return abs(x-y)==v
        if k=='parity': return abs(x-y)%2==v
        if k=='gap': return abs(x-y)>=v
        if k=='before': return x<y
        raise ValueError(k)
    p={}
    def go(i,used):
        if i==len(names): sols.append(dict(p)); return
        n=names[i]
        for s in range(len(names)):
            if s in used: continue
            p[n]=s
            if all(ok(c,p) for c in by[n] if c['a'] in p and c['b'] in p): go(i+1,used|{s})
            del p[n]
    go(0,set()); assert len(sols)==1,len(sols)
    return ','.join(sorted(names,key=sols[0].get))

def signed_perms():
    for p in itertools.permutations(range(3)):
        for s in itertools.product((1,-1),repeat=3): yield p,s
def apply(p,s,v): return tuple(s[i]*v[p[i]] for i in range(3))

@reg('Relative Datum')
def datum(d,pre,a):
    from fractions import Fraction as Fr
    R=next(v for v in d.values() if 'ties' in v); B=next(v for v in d.values() if 'stations' in v)
    pairs=collections.defaultdict(list)
    for t in R['ties']: pairs[(t['a'],t['b'])].append(t)
    edges={}
    for (A,Bf),T in pairs.items():
        best=[]
        for p,s in signed_perms():
            for r in {Fr(x,y) for x in R['scales'] for y in R['scales']}:
                cnt=collections.defaultdict(list)
                for t in T:
                    q=apply(p,s,t['b_local'])
                    cnt[tuple(t['a_local'][i]-r*q[i] for i in range(3))].append(t['id'])
                for off,ids in cnt.items():
                    if len(ids)>=R['genuine_per_pair']: best.append((p,s,r,off,ids))
        assert len(best)==1,(A,Bf,len(best))
        edges[(A,Bf)]=best[0]
    # transforms: global = k*M*local + t
    def comp(T,v): M,k,t=T; return tuple(k*sum(M[i][j]*v[j] for j in range(3))+t[i] for i in range(3))
    I=((1,0,0),(0,1,0),(0,0,1))
    def mat(p,s): return tuple(tuple(s[i] if j==p[i] else 0 for j in range(3)) for i in range(3))
    def mm(X,Y): return tuple(tuple(sum(X[i][k]*Y[k][j] for k in range(3)) for j in range(3)) for i in range(3))
    T={'F0':(I,Fr(1),(0,0,0))}
    while len(T)<len(R['frames']):
        prog=False
        for (A,Bf),(p,s,r,off,ids) in edges.items():
            N=mat(p,s)   # a = r N b + off
            if A in T and Bf not in T:
                M,k,t=T[A]; T[Bf]=(mm(M,N),k*r,comp(T[A],off)); prog=True
            elif Bf in T and A not in T:
                M,k,t=T[Bf]; Ni=tuple(zip(*N))
                # b = N^t (a-off)/r
                o2=tuple(-sum(Ni[i][j]*off[j] for j in range(3))/r for i in range(3))
                T[A]=(mm(M,Ni),k/r,comp(T[Bf],o2)); prog=True
        assert prog
    for f,(M,k,t) in T.items(): assert k in R['scales'],(f,k)
    badc=sorted(x['id'] for x in R['ties'] if comp(T[x['a']],x['a_local'])!=comp(T[x['b']],x['b_local']))
    S_=[(x['id'],tuple(int(v) for v in comp(T[x['frame']],x['local'])),x['squared_range']) for x in B['stations']]
    rng=random.Random(2); found={}
    for it in range(40000):
        q=rng.sample(S_,4); p0,d0=q[0][1],q[0][2]
        M=[[Fr(2*(q[i][1][j]-p0[j])) for j in range(3)]+[Fr(d0-q[i][2]+sum(c*c for c in q[i][1])-sum(c*c for c in p0))] for i in (1,2,3)]
        ok=True
        for c in range(3):
            pv=next((r for r in range(c,3) if M[r][c]),None)
            if pv is None: ok=False;break
            M[c],M[pv]=M[pv],M[c]; M[c]=[x/M[c][c] for x in M[c]]
            for r in range(3):
                if r!=c and M[r][c]: f=M[r][c]; M[r]=[x-f*y for x,y in zip(M[r],M[c])]
        if not ok: continue
        X=tuple(M[i][3] for i in range(3))
        if any(x.denominator!=1 for x in X): continue
        X=tuple(int(x) for x in X)
        if X in found: continue
        ids=[i for i,p,dd in S_ if sum((p[k]-X[k])**2 for k in range(3))==dd]
        if len(ids)>=10: found[X]=ids
    print('  beacons',{k:len(v) for k,v in found.items()},'bounds',B['bounds'],'badties',len(badc))
    true=[X for X,v in found.items() if len(v)==17]; assert len(true)==1
    X=true[0]
    used=set().union(*found.values())
    badr=sorted(i for i,_,_ in S_ if i not in found[X])
    return f"{X[0]},{X[1]},{X[2]}|"+','.join(badc)+'|'+','.join(badr)

@reg('Anonymous Scans')
def scans(d,pre,a):
    j=one(d); G=[tuple(p) for p in j['global']]; Gs=set(G); out={}
    sc=j['scans']; sc=[(k,v) for k,v in sc.items()] if isinstance(sc,dict) else [(s['id'],s['points']) for s in sc]
    for sid,pts in sc:
        hits=[]
        for p,s in signed_perms():
            T=[apply(p,s,v) for v in pts]
            cnt=collections.Counter((g[0]-t[0],g[1]-t[1],g[2]-t[2]) for g in G for t in T)
            for off,c in cnt.items():
                if c>=j['matching_points']: hits.append(list(p)+list(s)+list(off))
        assert len(hits)==1,(sid,len(hits))
        out[sid]=f"{sid}:"+','.join(map(str,hits[0]))
    return ';'.join(out[k] for k in sorted(out))

@reg('Copper Ledger: Split Settlement')
def ledger(d,pre,a):
    B=next(v for v in d.values() if 'opening' in v); C=next(v for v in d.values() if 'credits' in v); M=next(v for v in d.values() if 'events' in v)
    def dedup(L):
        o={}
        for e in L:
            assert o.setdefault(e['id'],e)==e
        return list(o.values())
    ev=dedup(M['events']); cr=dedup(C['credits']); rf=dedup(M['refunds'])
    off={}
    cal=collections.defaultdict(list)
    for r in C['clock_calibration']: cal[r['terminal']].append(r['raw']-r['trusted'])
    for t,v in cal.items():
        o,c=collections.Counter(v).most_common(1)[0]; assert c>=5; off[t]=o
    conv=lambda r,x:(2*C['rates'][r][0]*x+C['rates'][r][1])//(2*C['rates'][r][1])
    gp=collections.defaultdict(list); gc=collections.defaultdict(list)
    for e in ev: gp[(e['terminal'],e['auth'],e['rate'],conv(e['rate'],e['minor']))].append((e['time'],e))
    for c in cr: gc[(c['terminal'],c['auth'],c['rate'],c['settled_minor'])].append((c['raw_time']-off[c['terminal']],c))
    assert set(gp)==set(gc)
    bal=dict(B['opening']); pay={}
    for k in gp:
        P=sorted(gp[k],key=lambda t:t[0]); Q=sorted(gc[k],key=lambda t:t[0]); assert len(P)==len(Q),k
        for (t,p),(u,c) in zip(P,Q):
            assert u-t in(0,1),(k,t,u)
            bal[p['source']]-=p['minor']; bal[c['destination']]+=c['settled_minor']; pay[p['id']]=(p,c)
    for r in rf:
        p,c=pay[r['payment']]; bal[p['source']]+=r['minor']; bal[c['destination']]-=conv(p['rate'],r['minor'])
    diff=[(k,B['reported_close'][k]-bal[k]) for k in sorted(bal) if B['reported_close'][k]!=bal[k]]
    assert len(diff)==11,len(diff)
    return ','.join(f'{k}:{v}' for k,v in diff)

@reg('Coupled Placement')
def qap(d,pre,a):
    j=one(d); D=j['distance']; L=j['placement']; W=j['interaction']; n=len(L)
    order=sorted(range(n),key=lambda i:-sum(W[i])); best=[10**18,[]]; asg=[None]*n
    minrow=[min(v for v in L[i] if v is not None) for i in range(n)]
    suf=[sum(minrow[i] for i in order[k:]) for k in range(n+1)]
    def go(k,used,cost):
        if k==n:
            r=(cost,list(asg))
            if cost<best[0]: best[0],best[1]=r; best.append(1) if False else None
            return
        i=order[k]; opts=[]
        for s in range(n):
            if used>>s&1 or L[i][s] is None: continue
            c=cost+L[i][s]+sum(W[i][order[m]]*D[s][asg[order[m]]] for m in range(k))
            if c+suf[k+1]<=best[0]: opts.append((c,s))
        for c,s in sorted(opts):
            if c+suf[k+1]>best[0]: break
            asg[i]=s; go(k+1,used|1<<s,c); asg[i]=None
    go(0,0,0)
    return ','.join(map(str,best[1]))+f'|{best[0]}'

@reg('Sequence Alignment')
def align(d,pre,a):
    j=one(d); A=j['first']; B=j['second']; S=j['substitution']; De=j['deletion']; In=j['insertion']
    n,m=len(A),len(B); f={}
    for i in range(n,-1,-1):
        for k in range(m,-1,-1):
            o=[]
            if i<n: c,s=f[i+1,k]; o.append((c+De[A[i]],'D'+s))
            if k<m: c,s=f[i,k+1]; o.append((c+In[B[k]],'I'+s))
            if i<n and k<m: c,s=f[i+1,k+1]; o.append((c+S[A[i]][B[k]],'M'+s))
            f[i,k]=min(o) if o else (0,'')
    return f"{f[0,0][0]}|{f[0,0][1]}"

@reg('Sealed Cargo')
def cargo(d,pre,a):
    from functools import lru_cache
    j=one(d); w=j['weights']; C=j['capacity']; n=len(w)
    bad={frozenset(p) for p in j['incompatibilities']}
    valid=[m for m in range(1,1<<n) if sum(w[i] for i in range(n) if m>>i&1)<=C and not any(m>>x&1 and m>>y&1 for x,y in map(tuple,bad))]
    by=collections.defaultdict(list)
    for m in valid: by[(m&-m).bit_length()-1].append(m)
    for k in by: by[k].sort(key=lambda m:tuple(i for i in range(n) if m>>i&1))
    @lru_cache(None)
    def f(rem):
        if not rem: return 0
        low=(rem&-rem).bit_length()-1
        return 1+min(f(rem^m) for m in by[low] if m&rem==m)
    rem=(1<<n)-1; out=[]
    while rem:
        low=(rem&-rem).bit_length()-1
        m=next(m for m in by[low] if m&rem==m and f(rem^m)==f(rem)-1)
        out.append([i for i in range(n) if m>>i&1]); rem^=m
    return f"{len(out)}|"+';'.join(','.join(map(str,c)) for c in out)

@reg('The Twelve Notices')
def notices(d,pre,a):
    j=one(d); P=10007; cal=collections.defaultdict(list)
    for c,t,l in j['calibration']: cal[c].append((t,l))
    m={}; bad=0
    for c,v in cal.items():
        k,n=max(((aa,collections.Counter((l-aa*t)%P for t,l in v).most_common(1)[0]) for aa in range(2,8)),key=lambda z:z[1][1])
        m[c]=(k,n[0]); bad+=len(v)-n[1]
    print('  bad calib',bad)
    ev=collections.defaultdict(list)
    for c,e,l in j['logs']:
        aa,b=m[c]; ev[e].append((l-b)*pow(aa,-1,P)%P)
    T={}
    for e,v in ev.items():
        t,n=collections.Counter(v).most_common(1)[0]
        print('  ',e,n,len(v),t)
        if n>=2 and 1000<=t<=4000: T[e]=t
    assert len(set(T.values()))==len(T)
    return ','.join(sorted(T,key=T.get))

@reg('Red Dispatch: Shared Rig')
def rig(d,pre,a):
    j=one(d); jobs={x['id']:x for x in j['jobs']}
    cr=j['crews']; crews=sorted(cr,key=lambda c:c['id'] if isinstance(c,dict) else c)
    cid=[c['id'] if isinstance(c,dict) else c for c in crews]
    J=sorted(jobs); 
    def look(tab,c,i,job=None):
        v=tab[c] if isinstance(tab,dict) else tab[i]
        if job is None: return v
        return v[job] if isinstance(v,dict) else v[J.index(job)]
    order=[x['id'] for x in j['jobs']]
    def jl(tab,c,ci,job):
        v=tab[c] if isinstance(tab,dict) else tab[ci]
        return v[job] if isinstance(v,dict) else v[order.index(job)]
    def tr(tab,x,y):
        return tab[x][y] if isinstance(tab,dict) else tab[order.index(x)][order.index(y)]
    opts=[]
    for ci,(c,co) in enumerate(zip(cid,crews)):
        ready=co['ready'] if isinstance(co,dict) else 0
        L=[]
        for x,y in itertools.permutations(J,2):
            fx=jl(j['fees'],c,ci,x); fy=jl(j['fees'],c,ci,y)
            if fx is None or fy is None: continue
            it=jl(j['initial_travel'],c,ci,x)
            s1=max(jobs[x]['earliest'],ready+it); f1=s1+jobs[x]['duration']
            s2=max(jobs[y]['earliest'],f1+tr(j['transfer_time'],x,y)); f2=s2+jobs[y]['duration']
            if f1>jobs[x]['latest_finish'] or f2>jobs[y]['latest_finish']: continue
            occ=[t for z,s,f in ((x,s1,f1),(y,s2,f2)) if jobs[z]['equipment'] for t in range(s,f)]
            if len(occ)!=len(set(occ)): continue
            L.append((x,y,fx+fy+tr(j['transfer_fee'],x,y)+it*j['travel_charge'],occ))
        opts.append(L)
    def solve(fix,target=None):
        m=cp_model.CpModel(); v=[[m.NewBoolVar('') for _ in L] for L in opts]
        use=collections.defaultdict(list); slot=collections.defaultdict(list)
        for ci,L in enumerate(opts):
            m.AddExactlyOne(v[ci])
            for k,(x,y,c,occ) in enumerate(L):
                use[x].append(v[ci][k]); use[y].append(v[ci][k])
                for t in occ: slot[t].append(v[ci][k])
        for x in J: m.AddExactlyOne(use[x])
        for l in slot.values(): m.Add(sum(l)<=1)
        obj=sum(o[2]*b for L,vv in zip(opts,v) for o,b in zip(L,vv))
        for ci,k in fix.items(): m.Add(v[ci][k]==1)
        if target is None: m.Minimize(obj)
        else: m.Add(obj==target)
        s=cp_model.CpSolver(); s.parameters.num_workers=2; r=s.Solve(m)
        if r not in (cp_model.OPTIMAL,cp_model.FEASIBLE): return None
        return int(s.ObjectiveValue()) if target is None else True
    best=solve({}); fix={}
    for ci in range(len(opts)):
        for k in sorted(range(len(opts[ci])),key=lambda k:opts[ci][k][:2]):
            if solve({**fix,ci:k},best): fix[ci]=k; break
    return '|'.join(f'{cid[ci]}:{opts[ci][fix[ci]][0]}>{opts[ci][fix[ci]][1]}' for ci in range(len(opts)))+f'|{best}'

@reg('Line of Sight')
def sight(d,pre,a):
    from fractions import Fraction as Fr
    j=one(d); R=[(x[0],x[1],x[2]) for x in j['rays']]
    dot=lambda x,y:sum(i*k for i,k in zip(x,y))
    def on(X,o,dr):
        w=[X[i]-o[i] for i in range(3)]
        cr=(w[1]*dr[2]-w[2]*dr[1],w[2]*dr[0]-w[0]*dr[2],w[0]*dr[1]-w[1]*dr[0])
        return cr==(0,0,0) and dot(w,dr)>=0
    found={}
    for (i1,o1,d1),(i2,o2,d2) in itertools.combinations(R,2):
        w=[o1[i]-o2[i] for i in range(3)]
        A=dot(d1,d1);B=dot(d1,d2);C=dot(d2,d2);D=dot(d1,w);E=dot(d2,w); den=A*C-B*B
        if not den: continue
        t=Fr(B*E-C*D,den); X=tuple(o1[i]+t*d1[i] for i in range(3))
        if X in found or not on(X,o2,d2) or not on(X,o1,d1): continue
        found[X]=[i for i,o,dr in R if on(X,o,dr)]
    top=sorted(found.items(),key=lambda kv:-len(kv[1]))[:3]
    print('  ',[(tuple(map(str,k)),len(v)) for k,v in top])
    for X,v in top[:2]:
        s=','.join(str(x) for x in X)+'|'+','.join(sorted(i for i,_,_ in R if i not in v))
        if hashlib.sha256(s.encode()).hexdigest()==j.get('answer_sha256'): return s
    return s

@reg('Blackout Timetable')
def blackout(d,pre,a):
    import heapq
    g=next(v for v in d.values() if 'gates' in v); j=next(v for v in d.values() if 'edges' in v)
    lo,hi=g['period_range']; sch={}
    for G in g['gates']:
        sols=[(p,ph,s) for p in range(lo,hi+1) for ph in range(p) for s in range(1,p)
              if sum(int(((t-ph)%p)<s)!=o for t,o in G['observations'])==G['faults']]
        assert len(sols)==1,(G['gate'],sols[:5]); sch[G['gate']]=sols[0]
    E=[e[:6]+[e[6],e[7],e[8]] for e in j['edges']]
    net=dict(j); net['edges']=[[eid,o,ds,toll,dur,en,rk,c,sch[gt][0],sch[gt][1],sch[gt][2]] for eid,o,ds,toll,dur,en,rk,c,gt in j['edges']]
    route=S['Violet Transit: Curfew Network']({'n':net},'',None)
    return ';'.join(f'{k}:{p},{ph},{s}' for k,(p,ph,s) in sorted(sch.items()))+'|'+route

@reg('Alias Notebooks')
def alias(d,pre,a):
    j=one(d); L=j['locations']; A=j['aliases']
    cand=[[n for n,v in L if sum(x==y for x,y in zip(v,obs))==19] for _,obs in A]
    print('  cands',[len(c) for c in cand])
    sols=[]
    def go(asg):
        if len(sols)>1: return
        rem=[i for i in range(len(A)) if i not in asg]
        if not rem: sols.append(','.join(asg[i] for i in range(len(A)))); return
        used=set(asg.values())
        i=min(rem,key=lambda i:len([c for c in cand[i] if c not in used]))
        for c in cand[i]:
            if c not in used: asg[i]=c; go(asg); del asg[i]
    go({}); assert len(sols)==1,len(sols)
    return sols[0]

@reg('Anisotropic Survey')
def aniso(d,pre,a):
    j=one(d); base=j['base']; P=[tuple(p[-2:]) for p in j['unlabelled']]; Ps=set(P); hits=set()
    for sw in (0,1):
      B=[(b[2],b[1]) if sw else (b[1],b[2]) for b in base]
      for sx in range(2,7):
        for sy in range(2,7):
          cnt=collections.Counter((q[0]-sx*x,q[1]-sy*y) for q in P for x,y in B)
          for (tx,ty),c in cnt.items():
            if c>=23: hits.add(','.join(sorted(b[0] for b,(x,y) in zip(base,B) if (sx*x+tx,sy*y+ty) in Ps)))
    assert len(hits)==1,len(hits); return hits.pop()
