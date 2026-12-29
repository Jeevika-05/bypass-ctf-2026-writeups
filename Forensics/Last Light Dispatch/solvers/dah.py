"""One solver per puzzle type: fn(obs: {name: json}, puzzle) -> canonical answer string."""
import itertools, random, json
import numpy as np
REG={}
def reg(name):
    def f(fn): REG[name]=fn; return fn
    return f

@reg('Polyform Foundry')
def polyform(obs,q):
    d=obs['foundry.json']; W,H=d['width'],d['height']
    free={(x,y) for x in range(W) for y in range(H)}-{tuple(h) for h in d['holes']}
    place={}
    for pid,cells in d['pieces'].items():
        ax,ay=d['anchors'][pid]; out=set()
        for sw,sx,sy in itertools.product((0,1),(1,-1),(1,-1)):
            t=[((y if sw else x)*sx,(x if sw else y)*sy) for x,y in cells]
            for tx,ty in t:                       # this cell sits on the anchor
                s=frozenset((x-tx+ax,y-ty+ay) for x,y in t)
                if s<=free and not any(tuple(d['anchors'][o])in s for o in d['anchors'] if o!=pid): out.add(s)
        place[pid]=list(out)
    cols={('p',p) for p in place}|{('c',c) for c in free}
    rows={(p,i):[('p',p)]+[('c',c) for c in s] for p,l in place.items() for i,s in enumerate(l)}
    X={c:set() for c in cols}
    for r,l in rows.items():
        for c in l: X[c].add(r)
    sols=[]
    def search(sol):
        if len(sols)>1: return
        if not X: sols.append(list(sol)); return
        c=min(X,key=lambda c:len(X[c]))
        for r in list(X[c]):
            removed=[]
            for j in rows[r]:
                for i in X[j]:
                    for k in rows[i]:
                        if k!=j: X[k].remove(i)
                removed.append(X.pop(j))
            sol.append(r); search(sol); sol.pop()
            for j in reversed(rows[r]):
                X[j]=removed.pop()
                for i in X[j]:
                    for k in rows[i]:
                        if k!=j: X[k].add(i)
    search([])
    assert len(sols)==1,len(sols)
    got={p:place[p][i] for p,i in sols[0]}
    return '|'.join(p+':'+','.join('%d.%d'%c for c in sorted(got[p],key=lambda c:(c[1],c[0]))) for p in sorted(got))

@reg('Interaction Ghost')
def ghost(obs,q):
    d=obs['samples.json']; rows=d['rows']; F=d['features']; need=len(rows)-d['corrupt_rows']
    X=np.array([r['features'] for r in rows],float); y=np.array([r['output'] for r in rows],float)
    rng=random.Random(1); found={}
    As={(i,j):np.column_stack([np.ones(len(rows)),X,X[:,i]*X[:,j]]) for i,j in itertools.combinations(range(F),2)}
    for trial in range(1500):
        for (i,j),A in As.items():
            s=rng.sample(range(len(rows)),F+2)
            try: c=np.linalg.solve(A[s],y[s])
            except np.linalg.LinAlgError: continue
            cr=np.round(c)
            if np.abs(c-cr).max()>1e-6 or np.abs(cr).max()>d['bound'] or cr[-1]==0: continue
            ok=np.abs(A@cr-y)<0.5
            if ok.sum()>=need: found[(i,j,tuple(int(v) for v in cr))]=[rows[k]['id'] for k in range(len(rows)) if not ok[k]]
        if found and trial>300: break
    assert len(found)==1,found
    (i,j,c),bad=next(iter(found.items()))
    return '%d,%d|%s|%s'%(i,j,','.join(map(str,c)),','.join(sorted(bad)))

# ---- modular linear algebra / polynomials (coefficients constant-first) ----
def solve_mod(A,b,p):
    """Return (particular solution, nullspace basis) of A x = b mod p, or None."""
    n=len(A[0]); M=[[v%p for v in r]+[c%p] for r,c in zip(A,b)]; piv=[]; r=0
    for c in range(n):
        k=next((i for i in range(r,len(M)) if M[i][c]),None)
        if k is None: continue
        M[r],M[k]=M[k],M[r]; inv=pow(M[r][c],-1,p); M[r]=[v*inv%p for v in M[r]]
        for i in range(len(M)):
            if i!=r and M[i][c]:
                f=M[i][c]; M[i]=[(a-f*z)%p for a,z in zip(M[i],M[r])]
        piv.append(c); r+=1
        if r==len(M): break
    if any(M[i][n] for i in range(r,len(M))): return None
    x=[0]*n
    for i,c in enumerate(piv): x[c]=M[i][n]
    null=[]
    for fc in sorted(set(range(n))-set(piv)):
        v=[0]*n; v[fc]=1
        for i,c in enumerate(piv): v[c]=-M[i][fc]%p
        null.append(v)
    return x,null
def trim(a):
    while a and a[-1]==0: a=a[:-1]
    return a
def pdivmod(a,b,p):
    a=trim([v%p for v in a]); b=trim(b); q=[0]*max(0,len(a)-len(b)+1); inv=pow(b[-1],-1,p)
    while len(a)>=len(b):
        f=a[-1]*inv%p; s=len(a)-len(b); q[s]=f
        for i,v in enumerate(b): a[s+i]=(a[s+i]-f*v)%p
        a=trim(a)
    return q,a
def pgcd(a,b,p):
    a,b=trim(a),trim(b)
    while b: a,b=b,pdivmod(a,b,p)[1]
    inv=pow(a[-1],-1,p); return [v*inv%p for v in a]
def peval(c,x,p):
    r=0
    for v in reversed(c): r=(r*x+v)%p
    return r
csv=lambda v:','.join(map(str,v))

@reg('Numbered Shares')
def shares(obs,q):
    d=obs['observations.json']; p=d['p']; deg,e=11,9
    table={((x*x+17*x+9)%p,(x**3+3*x)%p):x for x in range(1,101)}
    pts=[(table[(a,b)],y) for a,b,y in d['shares']]
    A=[[pow(x,i,p) for i in range(deg+e+1)]+[-y*pow(x,i,p) for i in range(e)] for x,y in pts]
    s=solve_mod(A,[y*pow(x,e,p) for x,y in pts],p)[0]
    Q,E=s[:deg+e+1],s[deg+e+1:]+[1]
    f,rem=pdivmod(Q,E,p); assert not rem
    f=(f+[0]*12)[:deg+1]; ans=csv(f)
    import hashlib
    if 'answer_sha256' in d: assert hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']
    return ans

@reg('Rational Refraction')
def rational(obs,q):
    d=obs['fractional.json']; p=d['prime']; dn,dd,e=d['numerator_degree'],d['denominator_degree'],d['faults']
    A=[[pow(x,i,p) for i in range(dn+e+1)]+[-y*pow(x,i,p) for i in range(dd+e)] for x,y in d['rows']]
    s=solve_mod(A,[y*pow(x,dd+e,p) for x,y in d['rows']],p)[0]
    N,D=s[:dn+e+1],s[dn+e+1:]+[1]
    g=pgcd(N,D,p); N,r1=pdivmod(N,g,p); D,r2=pdivmod(D,g,p); assert not r1 and not r2
    inv=pow(D[-1],-1,p); N=[v*inv%p for v in trim(N)]; D=[v*inv%p for v in trim(D)]
    N=(N+[0]*(dn+1))[:dn+1]; assert len(D)==dd+1
    bad=sorted(x for x,y in d['rows'] if peval(D,x,p)==0 or peval(N,x,p)*pow(peval(D,x,p),-1,p)%p!=y)
    assert len(bad)==e
    return csv(N)+'|'+csv(D)+'|'+csv(bad)

@reg('Serial Operators')
def serial(obs,q):
    d=obs['observations.json']; p=d['p']; F={}
    for l in set(d['program']):
        pts=[(x,y) for k,x,y in d['probes'] if k==l]
        best=None
        for (x1,y1),(x2,y2) in itertools.combinations(pts,2):
            if x1==x2: continue
            a=(y1-y2)*pow(x1-x2,-1,p)%p; b=(y1-a*x1)%p
            n=sum((a*x+b)%p==y for x,y in pts)
            if not best or n>best[0]: best=(n,a,b)
        F[l]=best[1:]
    v=d['terminal']
    for l in reversed(d['program']):
        a,b=F[l]; v=(v-b)*pow(a,-1,p)%p
    ans=str(v)
    check_sha(d,ans); return ans

def check_sha(d,ans):
    import hashlib
    if isinstance(d,dict) and 'answer_sha256' in d: assert hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256'],'sha mismatch '+ans[:80]

def ppm(o):
    import base64
    b=base64.b64decode(o['base64']) if isinstance(o,dict) else o
    parts=b.split(b'\n',3); w,h=map(int,parts[1].split())
    return np.frombuffer(parts[3],np.uint8).reshape(h,w,3).astype(int)

@reg('Mosaic of Salt: Damaged Tesserae')
def mosaic(obs,q):
    d=obs['mural-card.json']; n=d['size']; thr=d['threshold']
    tiles={k.split('/')[1][:-4]:ppm({'base64':v['base64']} if isinstance(v,dict) else v) for k,v in obs.items() if k.startswith('tiles/')}
    ids=sorted(tiles); E={}; dark={}
    for t in ids:
        for k in range(4):
            im=np.rot90(tiles[t],-k)
            e=[im[0,1:-1],im[1:-1,-1],im[-1,::-1][1:-1],im[::-1,0][1:-1]]   # N E S W, clockwise
            E[t,k]=e; dark[t,k]=[bool(x.max()<=6) for x in e]
    opts=[(t,k) for t in ids for k in range(4)]
    border=lambda r,c:[r==0,c==n-1,r==n-1,c==0]
    dom={(r,c):{o for o in opts if dark[o]==border(r,c)} for r in range(n) for c in range(n)}
    dom[0,0]={o for o in dom[0,0] if o[0]==d['anchor']}
    idx={o:i for i,o in enumerate(opts)}
    M={s:np.array([E[o][s] for o in opts]).reshape(len(opts),-1,3) for s in range(4)}
    compat={}
    for s,t in ((1,3),(2,0)):
        C=np.array([np.abs(M[s][i][None]-M[t][:,::-1]).sum((1,2)) for i in range(len(opts))])<=thr
        compat[s]=C
        compat[t]=C.T
    nb=((-1,0,0),(0,1,1),(1,0,2),(0,-1,3))
    def search(dom,done):
        if len(done)==n*n: return done
        cell=min((c for c in dom if c not in done),key=lambda c:len(dom[c]))
        for o in sorted(dom[cell]):
            new=dict(dom); new[cell]={o}; ok=True
            for c in new:
                if c!=cell: new[c]={x for x in new[c] if x[0]!=o[0]}
            for dr,dc,s in nb:
                c=(cell[0]+dr,cell[1]+dc)
                if c in new and c not in done:
                    new[c]={x for x in new[c] if compat[s][idx[o],idx[x]]}
            if all(new[c] for c in new):
                res=search(new,{**done,cell:o})
                if res: return res
        return None
    sol=search(dom,{})
    return ','.join('%s:%d'%sol[r,c] for r in range(n) for c in range(n))

from ortools.sat.python import cp_model
def cpsolve(m,vars_,unique=True,limit=300):
    s=cp_model.CpSolver(); s.parameters.max_time_in_seconds=limit; s.parameters.num_workers=8
    st=s.solve(m); assert st in (cp_model.OPTIMAL,cp_model.FEASIBLE),s.status_name(st)
    return [s.value(v) for v in vars_]

@reg('Cipher Cages')
def cages(obs,q):
    d=obs['cages.json']; n=d['size']; m=cp_model.CpModel()
    v=[m.new_int_var(1,n,'') for _ in range(n*n)]
    for i in range(n):
        m.add_all_different(v[i*n:i*n+n]); m.add_all_different(v[i::n])
    for c in d['cages']: m.add(sum(v[i] for i in c['cells'])==c['sum'])
    for i,x in d['givens']: m.add(v[i]==x)
    ans=''.join(map(str,cpsolve(m,v))); check_sha(d,ans); return ans

@reg('Broken Telegraph: Lost Codebook')
def telegraph(obs,q):
    import zlib
    d=obs['telegraph.json']; L=d['partial_lengths']; miss=sorted(k for k in L if L[k] is None)
    bits=[int(b) for b in d['transmitted_bits']]; n=len(bits); nl=d['lanes']
    order=[i for r in range(nl) for i in range(r,n,nl)]
    bursts=[[(s,l) for l in d['burst_lengths'] for s in range(a,b-l+1)] for a,b in d['burst_windows']]
    res=set()
    for perm in set(itertools.permutations(d['erased_length_multiset'])):
        T={**L,**dict(zip(miss,perm))}
        code=0; prev=0; tab={}
        for ch,l in sorted(T.items(),key=lambda kv:(kv[1],kv[0])):
            code<<=l-prev; prev=l; tab[format(code,'0%db'%l)]=ch; code+=1
        for b1,b2 in itertools.product(*bursts):
            t=bits[:]
            for s,l in (b1,b2):
                for i in range(s,s+l): t[i]^=1
            o=[0]*n
            for k,i in enumerate(order): o[i]=t[k]
            out=[]; cur=''
            for b in o:
                cur+='01'[b]
                if cur in tab:
                    out.append(tab[cur]); cur=''
                    if len(out)>d['plaintext_length']: break
                elif len(cur)>16: break
            txt=''.join(out)
            if not cur and len(txt)==d['plaintext_length'] and zlib.crc32(txt.encode())==d['crc32']:
                res.add(txt+'|%d:%d,%d:%d|'%(b1+b2)+','.join('%s:%d'%(c,T[c]) for c in miss))
    assert len(res)==1,res
    ans=res.pop(); check_sha(d,ans); return ans

@reg('Serpentine Film')
def film(obs,q):
    d=obs['observations.json']; W=d['width']; A=d['alphabet']
    rows={y:(px,mk^17) for y,px,mk in d['rows']}
    cands=[]
    for mode in itertools.product((0,1),(0,1),(0,1)):
        rev,mm,when=mode
        flat=[]
        for y in range(len(rows)):
            px,mk=rows[y]
            if y%2 and rev: px=px[::-1]
            flat+=[(v^mk) if mm==0 else (v-mk)%32 for v in px]
        s=''.join(A[flat[i]] for i in d['indices'])
        cands.append(s)
    for s in cands:
        import hashlib
        if hashlib.sha256(s.encode()).hexdigest()==d['answer_sha256']: return s
    raise AssertionError(cands)

@reg('Column Cipher')
def column(obs,q):
    d=obs['observations.json']; P=d['probes']; N=7
    pairs=[(p[i:i+N],c[i:i+N]) for p,c in P for i in range(0,len(p),N)]
    opts=[]
    for j in range(N):          # cipher position j <- plaintext position i
        o=[]
        for i in range(N):
            m={}
            if all(m.setdefault(p[i],c[j])==c[j] for p,c in pairs): o.append(i)
        opts.append(o)
    res=set()
    for perm in itertools.product(*opts):
        if len(set(perm))<N: continue
        m={}
        if not all(m.setdefault(p[perm[j]],c[j])==c[j] for p,c in pairs for j in range(N)): continue
        if len(set(m.values()))!=len(m): continue
        inv={v:k for k,v in m.items()}
        ct=d.get('ciphertext') or d.get('target'); out=''
        for b in range(0,len(ct),N):
            blk=['?']*N
            for j in range(N): blk[perm[j]]=inv[ct[b+j]]
            out+=''.join(blk)
        res.add(out)
    assert len(res)==1,res
    ans=res.pop()[:d['length']]; check_sha(d,ans); return ans

def bw(pts,deg,e,p):
    """Berlekamp-Welch: polynomial of degree<=deg agreeing with all but <=e points."""
    A=[[pow(x,i,p) for i in range(deg+e+1)]+[-y*pow(x,i,p) for i in range(e)] for x,y in pts]
    r=solve_mod(A,[y*pow(x,e,p) for x,y in pts],p)
    assert r
    s=r[0]; Q,E=s[:deg+e+1],s[deg+e+1:]+[1]
    f,rem=pdivmod(Q,E,p); assert not rem
    return (f+[0]*(deg+1))[:deg+1]

@reg('Field of Mirrors')
def mirrors(obs,q):
    from sympy import primerange
    b=obs['bench.json']; d=obs['mirrors.json']; deg=d['degree']
    lo,hi=b['prime_interval']
    good=[p for p in primerange(lo,hi+1) if sum((a*bb+c)%p==r for a,bb,c,r in b['register_tests'])>=len(b['register_tests'])-b['register_faults']]
    assert len(good)==1; p=good[0]
    T=b['tag_calibration']; sols=set()
    for (x1,t1),(x2,t2) in itertools.combinations(T,2):
        if (x1-x2)%p==0: continue
        g=(t1-t2)*pow(x1-x2,-1,p)%p; o=(t1-g*x1)%p
        if sum((g*x+o)%p==t for x,t in T)>=len(T)-b['tag_faults']: sols.add((g,o))
    assert len(sols)==1; g,o=sols.pop()
    ts=[r['tag'] for r in d['rows']]; xs=[(t-o)*pow(g,-1,p)%p for t in ts]
    e=d['corrupted_pairs']
    import hashlib
    cands=[]
    for pts in (ts,xs):
        try:
            S=bw([(t,sum(r['pair'])%p) for t,r in zip(pts,d['rows'])],deg,e,p)
            P=bw([(t,r['pair'][0]*r['pair'][1]%p) for t,r in zip(pts,d['rows'])],2*deg,e,p)
        except AssertionError: continue
        # D=(f-g)^2 = S^2-4P is a perfect square polynomial
        D=[0]*(2*deg+1)
        for i,a in enumerate(S):
            for j,c in enumerate(S): D[i+j]=(D[i+j]+a*c)%p
        D=trim([(u-4*v)%p for u,v in zip(D,P)])
        from sympy import sqrt_mod
        m=(len(D)-1)//2; lead=sqrt_mod(D[-1],p); R=[0]*(m+1); R[m]=lead; inv=pow(2*lead,-1,p)
        for k in range(m-1,-1,-1):
            s=sum(R[i]*R[m+k-i] for i in range(k+1,m) if 0<=m+k-i<=m)
            R[k]=(D[m+k]-s)*inv%p
        R+=[0]*(deg+1-len(R)); h=pow(2,-1,p)
        f1=[(a+r)*h%p for a,r in zip(S,R)]; f2=[(a-r)*h%p for a,r in zip(S,R)]
        bad=sorted(x for t,x,r in zip(pts,xs,d['rows']) if sorted((peval(f1,t,p),peval(f2,t,p)))!=sorted(r['pair']))
        if len(bad)!=e: continue
        lo_,hi_=sorted([f1,f2])
        cands.append('%d,%d,%d|'%(p,g,o)+csv(lo_)+'|'+csv(hi_)+'|'+csv(bad))
    for c in cands:
        if hashlib.sha256(c.encode()).hexdigest()==d.get('answer_sha256',b.get('answer_sha256')): return c
    return cands if len(cands)>1 else cands[0]

def raw(o):
    import base64
    return base64.b64decode(o['base64'])

@reg('Lane Permutation')
def lanes(obs,q):
    import hashlib
    d=obs['card.json']; W=d['width']
    cal=[(bytes.fromhex(a),bytes.fromhex(b)) for a,b in d['calibration']]
    perm=[];mask=[]
    for j in range(W):
        found=[(i,k) for i in range(W) for k in range(256) if sum(a[i]^k==b[j] for a,b in cal)>=len(cal)-d['faults']]
        assert len(found)==1,(j,found); perm.append(found[0][0]); mask.append(found[0][1])
    L=[raw(obs['lanes/%d.bin'%j]) for j in range(W)]
    out=bytearray(len(L[0])*W)
    for j in range(W):
        for r,v in enumerate(L[j]): out[r*W+perm[j]]=v^mask[j]
    data=bytes(out[:d['size']])
    assert hashlib.sha256(data).hexdigest()==d['archive_sha256']
    return data[256:304].decode('ascii')

@reg('Coupled Placement')
def placement(obs,q):
    d=obs['placement.json']; C=d['placement']; n=len(C); BIG=10**9
    C=np.array([[BIG if v is None else v for v in r] for r in C],np.int64)
    D=np.array(d['distance']); I=np.array(d['interaction'])
    head=3; tails=np.array(list(itertools.permutations(range(n-head))),np.int8)
    best=BIG; arg=None; ties=0
    for pre in itertools.permutations(range(n),head):
        rest=np.array([s for s in range(n) if s not in pre])
        P=np.empty((len(tails),n),np.int64); P[:,:head]=pre; P[:,head:]=rest[tails]
        cost=C[np.arange(n),P].sum(1)
        keep=cost<min(best+1,BIG); P=P[keep]; cost=cost[keep]
        for i in range(n):
            for j in range(i+1,n):
                if I[i,j]: cost=cost+I[i,j]*D[P[:,i],P[:,j]]
        if len(cost):
            m=cost.min()
            if m<best: best=int(m); arg=P[cost.argmin()].tolist(); ties=int((cost==m).sum())
            elif m==best: ties+=int((cost==m).sum())
    assert ties==1
    ans=csv(arg)+'|%d'%best; check_sha(d,ans); return ans

@reg('State Echo')
def echo(obs,q):
    import zlib, hashlib, ast
    d=obs['compound-traces.json']; r=obs['recording.json']
    S=d['states']; A=d['input_symbols']; T=d['traces']; n=len(S); k=len(A); si={s:i for i,s in enumerate(S)}
    m=cp_model.CpModel()
    out=[m.new_int_var(0,255,'') for _ in range(n*k)]; nxt=[m.new_int_var(0,n-1,'') for _ in range(n*k)]
    for s in range(n): m.add_all_different(out[s*k:s*k+k])
    soft=[]
    for t in T:
        st=m.new_constant(si[t['start']])
        for p,(ch,o) in enumerate(zip(t['inputs'],t['outputs'])):
            idx=m.new_int_var(0,n*k-1,''); m.add(idx==k*st+A.index(ch))
            ev=m.new_int_var(0,255,''); m.add_element(idx,out,ev)
            if p==1:
                b=m.new_bool_var(''); m.add(ev==o).only_enforce_if(b); m.add(ev!=o).only_enforce_if(~b); soft.append(b)
            else: m.add(ev==o)
            ns=m.new_constant(si[t['end']]) if p==len(t['inputs'])-1 else m.new_int_var(0,n-1,'')
            m.add_element(idx,nxt,ns); st=ns
    m.maximize(sum(soft))
    v=cpsolve(m,out+nxt); O,N=v[:n*k],v[n*k:]
    st=si[r['initial']]; msg=''
    for b in r['encoded']:
        a=O[st*k:st*k+k].index(b); msg+=A[a]; st=N[st*k+a]
    assert S[st]==r['terminal'] and zlib.crc32(msg.encode())==int(r['crc32'])
    table='\n'.join('%s,%s,%d,%s'%(S[s],A[a],O[s*k+a],S[N[s*k+a]]) for s in range(n) for a in range(k))
    return msg+'|'+hashlib.sha256(table.encode()).hexdigest()

@reg('Exponent Ledger')
def ledger(obs,q):
    d=obs['observations.json']; p=d['p']; E=[]
    for b,v in d['calibration']:
        x=1
        for e in range(65536):
            if x==v: break
            x=x*b%p
        assert e%2; E.append(e)
    ans=''.join(chr(pow(c,pow(E[j%8],-1,65536),p)) for j,c in enumerate(d['target']))
    check_sha(d,ans); return ans

@reg('Interference Spectrum')
def spectrum(obs,q):
    d=obs['spectrum-graph.json']; C=d['costs']; n=len(C); K=len(C[0]); m=cp_model.CpModel()
    x=[[m.new_bool_var('') for _ in range(K)] for _ in range(n)]
    for r in x: m.add_exactly_one(r)
    for a,b in d['edges']:
        for c in range(K): m.add_bool_or([~x[a][c],~x[b][c]])
    cost=sum(C[i][c]*x[i][c] for i in range(n) for c in range(K))
    flat=[v for r in x for v in r]
    best=sum(C[i][c]*val for (i,c),val in zip(itertools.product(range(n),range(K)),cpsolve((m.minimize(cost),m)[1],flat)))
    m.add(cost==best)
    m.minimize(sum(c*K**(n-1-i)*x[i][c] for i in range(n) for c in range(K)))
    v=cpsolve(m,flat)
    ans='%d|'%best+''.join(str(v[i*K:i*K+K].index(1)) for i in range(n))
    check_sha(d,ans); return ans

@reg('Fractional Press')
def press(obs,q):
    import zlib
    d=obs['press.json']; A=d['alphabet']; w=d['weights']; W=sum(w); cum=[sum(w[:i]) for i in range(len(w)+1)]
    tag=int(d['tag_hex'],16); den=1<<d['denominator_power']
    num,dn=tag,den; out=''
    for _ in range(d['length']):          # value = num/dn inside [0,1)
        t=num*W
        i=next(i for i in range(len(w)) if t<cum[i+1]*dn)
        out+=A[i]; num=t-cum[i]*dn; dn=dn*w[i]
    assert zlib.crc32(out.encode())==d['crc32']
    return out

@reg('Matching Vault')
def vault(obs,q):
    L=obs['left-register.json']['records']; d=obs['right-register.json']; R=d['records']; cal=d['calibration']
    need=len(cal)-d['calibration_faults']; T=[]
    for j in range(5):
        f=[(i,s,o) for i in range(5) for s in (1,-1) for o in {b[j]-s*a[i] for a,b in cal} if sum(s*a[i]+o==b[j] for a,b in cal)>=need]
        assert len(f)==1,(j,f); T.append(f[0])
    res=[]
    for l in L:
        v=[s*l['signature'][i]+o for i,s,o in T]
        hit=[r['id'] for r in R if sum(a==b for a,b in zip(v,r['signature']))>=4]
        assert len(hit)==1,hit; res.append((l['id'],hit[0]))
    assert len({b for a,b in res})==len(L)
    ans=','.join('%s:%s'%x for x in sorted(res)); check_sha(d,ans); return ans

def ransac_int(A,y,faults,lo,hi,seed=1,trials=200000):
    A=np.array(A,float); y=np.array(y,float); rng=random.Random(seed); n=A.shape[1]
    for _ in range(trials):
        s=rng.sample(range(len(y)),n)
        try: c=np.linalg.solve(A[s],y[s])
        except np.linalg.LinAlgError: continue
        cr=np.round(c)
        if np.abs(c-cr).max()<1e-6 and all(l<=v<=h for v,l,h in zip(cr,lo,hi)) and (np.abs(A@cr-y)>0.5).sum()<=faults:
            return [int(v) for v in cr]
    raise AssertionError('no model')

@reg('Resonance Kernel')
def resonance(obs,q):
    import zlib
    d=obs['impulse-calibration.json']; r=obs['shuffled-ring.json']; T=d['trials']
    clo,chi=d['coefficient_range']; blo,bhi=d['bias_range']
    c=ransac_int([s+[1] for s,v in T],[v for s,v in T],d['faults'],[1]+[clo]*8+[blo],[1]+[chi]*8+[bhi])
    k,bias=c[:9],c[9]; Y=r['samples']
    for rot in range(len(Y)):
        x=list(r['history_oldest_first'])
        for v in Y[rot:]+Y[:rot]:
            s=v-bias-sum(k[i]*x[-i] for i in range(1,9))
            if not 0<=s<128: break
            x.append(s)
        else:
            msg=''.join(map(chr,x[8:]))
            if zlib.crc32(msg.encode())==r['message_crc32']: return msg+'|'+csv(c)
    raise AssertionError('rotation')

def run_automaton(runs):
    """states of the regex 0* 1{r1} 0+ 1{r2} ... 0*; a None run means 1+."""
    trans=[]; state=0; start=0
    for i,r in enumerate(runs):
        trans.append((state,0,state))
        for j in range(r if r is not None else 1):
            trans.append((state,1,state+1)); state+=1
        if r is None: trans.append((state,1,state))
        if i<len(runs)-1: trans.append((state,0,state+1)); state+=1
    trans.append((state,0,state))
    return start,[state],trans

@reg('Ivory Mosaic: Missing Runs')
def nonogram(obs,q):
    d=obs['damaged-clues.json']; n=d['size']; m=cp_model.CpModel()
    g=[[m.new_bool_var('') for _ in range(n)] for _ in range(n)]
    for lines,clues in ((g,d['rows']),([list(c) for c in zip(*g)],d['columns'])):
        for line,c in zip(lines,clues):
            m.add(sum(line)==c['total'])
            s,f,t=run_automaton(c['runs']); m.add_automaton(line,s,f,t)
    h=n//2
    for cnt,(r0,c0) in zip(d['quadrants'],((0,0),(0,h),(h,0),(h,h))): m.add(sum(g[r][c] for r in range(r0,r0+h) for c in range(c0,c0+h))==cnt)
    m.add(sum(g[i][i] for i in range(n))==d['diagonals'][0]); m.add(sum(g[i][n-1-i] for i in range(n))==d['diagonals'][1])
    ans=''.join(map(str,cpsolve(m,[v for r in g for v in r]))); check_sha(d,ans); return ans

@reg('Unwritten Parities')
def parities(obs,q):
    import zlib
    d=obs['parity-card.json']; w=d['width']; N=w*w
    A=[];b=[]
    for i,v in d['known'].items() if isinstance(d['known'],dict) else d['known']:
        r=[0]*N; r[int(i)]=1; A.append(r); b.append(v)
    for p in d['parities']:
        r=[0]*N
        for i in p['cells']: r[i]^=1
        A.append(r); b.append(p['parity'])
    x,null=solve_mod(A,b,2); assert len(null)<=16
    hits=[]
    for bits in itertools.product((0,1),repeat=len(null)):
        v=x[:]
        for t,nv in zip(bits,null):
            if t: v=[a^c for a,c in zip(v,nv)]
        s=''.join(map(str,v))
        if zlib.crc32(s.encode())==d['checksum']: hits.append(s)
    assert len(hits)==1; return hits[0]

@reg('Mixed Radix')
def radix(obs,q):
    d=obs['observations.json']; B=d['bases']; n=len(B)
    def dig(v):
        o=[]
        for b in B: o.append(v%b); v//=b
        return o
    P=[(dig(v),e) for v,e in d['probes']]
    opts=[[i for i in range(n) if all(a[i]==e[j] for a,e in P)] for j in range(n)]
    perms=[p for p in itertools.product(*opts) if len(set(p))==n]
    res=set()
    for p in perms:
        a=[0]*n
        for j,i in enumerate(p): a[i]=d['target'][j]
        if all(x<b for x,b in zip(a,B)):
            v=0
            for x,b in zip(a[::-1],B[::-1]): v=v*b+x
            res.add(str(v))
    assert len(res)==1,res
    ans=res.pop(); check_sha(d,ans); return ans

@reg('Integer Lifts')
def lifts(obs,q):
    d=obs['observations.json']; v=[int(x) for x in d['terminal']]
    for i,j,c in reversed(d['operations']):
        assert i!=j; v[i]-=c*v[j]**2
    ans=csv(v); check_sha(d,ans); return ans

@reg('Root Register')
def roots(obs,q):
    d=obs['observations.json']; p=d['p']; x=np.arange(p,dtype=np.int64); r=np.zeros(p,np.int64)
    for c in reversed(d['coefficients']): r=(r*x+c)%p
    z=np.flatnonzero(r==0).tolist(); assert len(z)==9
    ans=csv(z); check_sha(d,ans); return ans

@reg('Sequence Alignment')
def align(obs,q):
    d=obs['alignment.json']; a,b=d['first'],d['second']; S,D,I=d['substitution'],d['deletion'],d['insertion']
    n,m=len(a),len(b); F=[[0]*(m+1) for _ in range(n+1)]
    for i in range(n,-1,-1):
        for j in range(m,-1,-1):
            if i==n and j==m: continue
            o=[]
            if i<n: o.append(D[a[i]]+F[i+1][j])
            if j<m: o.append(I[b[j]]+F[i][j+1])
            if i<n and j<m: o.append(S[a[i]][b[j]]+F[i+1][j+1])
            F[i][j]=min(o)
    i=j=0; s=''
    while i<n or j<m:
        if i<n and F[i][j]==D[a[i]]+F[i+1][j]: s+='D'; i+=1
        elif j<m and F[i][j]==I[b[j]]+F[i][j+1]: s+='I'; j+=1
        else: s+='M'; i+=1; j+=1
    ans='%d|%s'%(F[0][0],s); check_sha(d,ans); return ans

@reg('Masked Parity Volume')
def volume(obs,q):
    d=obs['observations.json']; P=d['probes']; need=len(P)-5
    T=[]
    for j in range(7):
        f=[(i,k) for i in range(7) for k in {e[j]^o[i] for o,e in P} if sum(o[i]^k==e[j] for o,e in P)>=need]
        assert len(f)==1,(j,f); T.append(f[0])
    out=b''
    for row in d['target']:
        o=[None]*7
        for j,(i,k) in enumerate(T):
            if row[j] is not None: o[i]=row[j]^k
        x=0
        for v in o:
            if v is not None: x^=v
        o=[x if v is None else v for v in o]; out+=bytes(o[:6])
    import hashlib
    for s in (out.decode('latin1'),out.rstrip(b'\0').decode('latin1')):
        if hashlib.sha256(s.encode()).hexdigest()==d['answer_sha256']: return s
    raise AssertionError(out)

@reg('Split Codeword')
def split(obs,q):
    d=obs['observations.json']; p=d['p']
    low=bw([(x,(y-pow(x,9,p))%p) for x,y in d['observations']],8,5,p)
    f=low+[1]; z=[x for x in range(p) if peval(f,x,p)==0]; assert len(z)==9
    ans=csv(z); check_sha(d,ans); return ans

@reg('Shifted Scanlines')
def scanlines(obs,q):
    d=obs['observations.json']; W=d['width']; out=''
    for r,a,b in d['scans']:
        s=max(range(W),key=lambda s:sum(a[j]==r[(j+s)%W] for j in range(W)))
        out+=d['alphabet'][s-1]
    check_sha(d,out); return out

@reg('Triangular Function')
def triangular(obs,q):
    d=obs['observations.json']; w=d['width']; P=d['probes']
    def solve2(rows):                     # rows: (mask of unknowns, rhs)
        piv={}
        for m,r in rows:
            while m:
                h=m.bit_length()-1
                if h in piv: m^=piv[h][0]; r^=piv[h][1]
                else: piv[h]=(m,r); break
            else:
                if r: return None
        sol=0
        for h in sorted(piv):
            m,r=piv[h]; r^=bin(m&sol&~(1<<h)).count('1')&1
            sol|=r<<h
        return sol
    F=[]
    for i in range(w):
        pairs=[None] if i<2 else list(itertools.combinations(range(i),2))
        hit=[]
        for pr in pairs:
            rows=[((x&((1<<i)-1))|(1<<i), ((y>>i)^(x>>i)^(((x>>pr[0])&(x>>pr[1])) if pr else 0))&1) for x,y in P]
            s=solve2(rows)
            if s is not None: hit.append((s,pr))
        assert len(hit)==1,(i,len(hit)); F.append(hit[0])
    out=b''
    for y in d['target']:
        x=0
        for i,(s,pr) in enumerate(F):
            v=((y>>i)&1)^(bin((x|(1<<i))&s).count('1')&1)^(((x>>pr[0])&(x>>pr[1])&1) if pr else 0)
            x|=v<<i
        out+=x.to_bytes(3,'little')
    ans=out.rstrip(b'\0').decode(); check_sha(d,ans); return ans

def wavdata(o):
    import io, wave, base64
    b=base64.b64decode(o['base64'] if isinstance(o,dict) else o)
    w=wave.open(io.BytesIO(b)); return np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels()).astype(float), w.getframerate()

@reg('Phantom Choir: Detuned Pilot')
def phantom(obs,q):
    import zlib
    c=obs['receiver-card.json']; A=c['alphabet']
    p,fs=wavdata(obs['pilot.wav']); x,fs=wavdata(obs['receiver.wav'])
    pd=p[:,0]-p[:,1]; nz=np.flatnonzero(np.abs(pd)>0.05*np.abs(pd).max())
    cut=np.flatnonzero(np.diff(nz)>40); st=np.r_[nz[0],nz[cut+1]]; en=np.r_[nz[cut],nz[-1]]+1
    lens=(en-st).tolist(); assert len(lens)==2,lens
    nom=c['nominal_pilot_samples']; ratio=sum(lens)/sum(nom)
    from fractions import Fraction
    fr=Fraction(ratio).limit_denominator(64); ratio=float(fr)
    D=[round(v*ratio) for v in nom]
    sig=x[:,0]-x[:,1]; N=len(sig); n=np.arange(N)
    freqs=[f/ratio for f in c['low_nominal_hz']+c['high_nominal_hz']]
    cum=np.vstack([np.r_[0,np.cumsum(sig*np.exp(-2j*np.pi*f*n/fs))] for f in freqs])
    total=len(c['sync'])+c['payload_symbols']+7
    best=None
    for first in (0,1):
        durs=[D[(first+i)%2] for i in range(total)]; off=np.r_[0,np.cumsum(durs)]
        for s in range(c['start_interval'][0],c['start_interval'][1]+1):
            if s+off[-1]>N: break
            P=np.abs(cum[:,s+off[1:]]-cum[:,s+off[:-1]])**2/np.array(durs)
            sc=P[:4].max(0).sum()+P[4:].max(0).sum()
            if not best or sc>best[0]: best=(sc,s,first,P)
    P=best[3]; txt=''.join(A[int(P[:4,i].argmax())*8+int(P[4:,i].argmax())] for i in range(total))
    ns=len(c['sync']); msg=txt[ns:-7]; crc=0
    for ch in txt[-7:]: crc=crc*32+A.index(ch)
    assert txt[:ns]==c['sync'] and crc==zlib.crc32(msg.encode()),(lens,fr,txt)
    return msg

@reg('Perspective Survey')
def survey(obs,q):
    from fractions import Fraction as Fr
    d=obs['observations.json']; C=[(x,y,Fr(u),Fr(v)) for x,y,u,v in d['control']]
    def eqs(c):
        x,y,u,v=c
        return [([x,y,1,0,0,0,-u*x,-u*y],101*u),([0,0,0,x,y,1,-v*x,-v*y],101*v)]
    def solve(M):
        n=8; M=[[Fr(a) for a in r]+[Fr(b)] for r,b in M]
        for c in range(n):
            k=next((i for i in range(c,n) if M[i][c]),None)
            if k is None: return None
            M[c],M[k]=M[k],M[c]
            for i in range(n):
                if i!=c and M[i][c]:
                    f=M[i][c]/M[c][c]; M[i]=[a-f*b for a,b in zip(M[i],M[c])]
        return [M[i][n]/M[i][i] for i in range(n)]
    def apply(h,x,y):
        den=h[6]*x+h[7]*y+101
        if not den: return None
        return ((h[0]*x+h[1]*y+h[2])/den,(h[3]*x+h[4]*y+h[5])/den)
    rng=random.Random(1)
    for _ in range(20000):
        h=solve([e for c in rng.sample(C,4) for e in eqs(c)])
        if h and sum(apply(h,x,y)==(u,v) for x,y,u,v in C)>=len(C)-5: break
    else: raise AssertionError('no homography')
    t=tuple(Fr(v) for v in d['photograph'])
    hit=[(x,y) for x in range(1,12) for y in range(1,12) if apply(h,x,y)==t]
    assert len(hit)==1
    ans='%d,%d'%hit[0]; check_sha(d,ans); return ans

@reg('Weighted Syntax')
def syntax(obs,q):
    d=obs['parse.json']; T=d['terminals']; S=d['symbols']; n=len(T); best={}
    for i,t in enumerate(T):
        for s in S: best[i,i+1,s]=(d['leaf_costs'][s][t],'%s(%d)'%(s,t))
    for L in range(2,n+1):
        for i in range(n-L+1):
            j=i+L
            for p,l,r,c in d['rules']:
                for k in range(i+1,j):
                    a=best.get((i,k,l)); b=best.get((k,j,r))
                    if a and b:
                        cost=a[0]+b[0]+c
                        cur=best.get((i,j,p))
                        if cur is None or cost<=cur[0]:
                            v=(cost,'%s(%s,%s)'%(p,a[1],b[1]))
                            if cur is None or v<cur: best[i,j,p]=v
    c,s=best[0,n,d['root']]; ans='%d|%s'%(c,s); check_sha(d,ans); return ans

@reg('Projection Calc')
def projection(obs,q):
    d=obs['projection.json']; W,H=d['width'],d['height']; m=cp_model.CpModel()
    v=[m.new_int_var(0,d['max_cell'],'') for _ in range(W*H)]
    for r in range(H): m.add(sum(v[r*W:r*W+W])==d['row_totals'][r])
    for c in range(W): m.add(sum(v[c::W])==d['column_totals'][c])
    ok=[]
    for e in d['measurements']:
        b=m.new_bool_var(''); m.add(sum(k*x for k,x in zip(e['mask'],v))==e['reading']).only_enforce_if(b); ok.append(b)
    m.maximize(sum(ok))
    g=cpsolve(m,v)
    bad=sorted(e['id'] for e in d['measurements'] if sum(k*x for k,x in zip(e['mask'],g))!=e['reading'])
    assert len(bad)==int(d['faults'])
    ans=''.join(map(str,g))+'|'+','.join(bad); check_sha(d,ans); return ans

@reg('Carry Cipher')
def carry(obs,q):
    d=obs['observations.json']; p=d['p']; P=d['probes']
    def dec(ct,a,b,R):
        S=R; inv=pow(a,-1,p); out=[]
        for y in ct:
            x=(y-b-S)*inv%p; out.append(x); S=(3*S+5*x+y)%p
        return out
    x0,y0=P[0][0],P[0][1]; hits=[]
    for a in range(1,p):
        for b in range(1,p):
            R=(y0[0]-a*x0[0]-b)%p
            if dec(y0,a,b,R)==x0 and all(dec(y,a,b,R)==x for x,y in P): hits.append((a,b,R))
    assert len(hits)==1,hits[:5]
    ans=bytes(dec(d['target'],*hits[0])).decode(); check_sha(d,ans); return ans

@reg('Threefold Budget')
def budget(obs,q):
    d=obs['budgets.json']; it=sorted(d['items'],key=lambda i:i['id']); m=cp_model.CpModel()
    x=[m.new_bool_var('') for _ in it]
    for k,B in enumerate(d['budgets']): m.add(sum(i['costs'][k]*v for i,v in zip(it,x))<=B)
    val=sum(i['value']*v for i,v in zip(it,x))
    m.maximize(val); best=sum(i['value']*s for i,s in zip(it,cpsolve(m,x)))
    m.clear_objective(); m.add(val==best)
    fixed=[]
    for k in range(len(it)):
        m.clear_assumptions(); m.add_assumptions([x[j] if f else ~x[j] for j,f in enumerate(fixed)]+[x[k]])
        s=cp_model.CpSolver(); fixed.append(s.solve(m) in (cp_model.OPTIMAL,cp_model.FEASIBLE))
    ans='%d|'%best+','.join(i['id'] for i,f in zip(it,fixed) if f); check_sha(d,ans); return ans

@reg('Feedback Alphabet')
def feedback(obs,q):
    d=obs['observations.json']; P=d['probes']; p=251
    total=sum(len(m) for m,c in P); hits=[]
    from collections import Counter
    for per in range(5,11):
        for a in range(p):
            for iv in [None]:
                K=[Counter() for _ in range(per)]
                for m,c in P:
                    for i in range(1,len(m)): K[i%per][(c[i]-m[i]-a*c[i-1])%p]+=1
                score=sum(k.most_common(1)[0][1] for k in K)
                if score>=total-len(P)-2: hits.append((score,per,a,[k.most_common(1)[0][0] for k in K]))
    best=max(h[0] for h in hits); hits=[h for h in hits if h[0]==best]
    per,a,k=hits[0][1:]
    res=set()
    ivs=[iv for iv in range(p) if sum((m[0]+k[0]+a*iv)%p==c[0] for m,c in P)>=len(P)-1]
    for iv in ivs:
        prev=iv; out=[]
        for i,c in enumerate(d['target']): out.append((c-k[i%per]-a*prev)%p); prev=c
        s=bytes(out).decode('latin1')
        import hashlib
        if hashlib.sha256(s.encode()).hexdigest()==d['answer_sha256']: return s
        res.add(s)
    raise AssertionError((len(hits),per,a,res))

@reg('Relative Datum')
def datum(obs,q):
    d=obs['relative-control.json']; R=obs['beacon-ranges.json']; need=d['genuine_per_pair']
    from collections import Counter
    T={d['global_frame']:[(j,1,0) for j in range(3)]}   # global_j = m*local[i]+o
    g=lambda f,p:[m*p[i]+o for i,m,o in T[f]]
    frames=d['frames']
    while len(T)<len(frames):
        prog=False
        for f in frames:
            if f in T: continue
            pairs=[]
            for t in d['ties']:
                for x,y in (('a','b'),('b','a')):
                    if t[x] in T and t[y]==f: pairs.append((t[x],g(t[x],t[x+'_local']),t[y+'_local']))
            for k in sorted({p[0] for p in pairs}):
                P=[(G,l) for kk,G,l in pairs if kk==k]; tr=[]
                for j in range(3):
                    hit=[]
                    for i in range(3):
                        for s in (1,-1):
                            for sc in d['scales']:
                                o,c=Counter(G[j]-s*sc*l[i] for G,l in P).most_common(1)[0]
                                if c>=need: hit.append((i,s*sc,o))
                    if len(hit)==1: tr.append(hit[0])
                if len(tr)==3 and len({t[0] for t in tr})==3: T[f]=tr; prog=True; break
        assert prog
    badc=sorted(t['id'] for t in d['ties'] if g(t['a'],t['a_local'])!=g(t['b'],t['b_local']))
    S=[(s['id'],g(s['frame'],s['local']),s['squared_range']) for s in R['stations']]
    lo,hi=R['bounds']; rng=random.Random(1); found={}
    for _ in range(4000):
        c=rng.sample(S,4); _,p0,r0=c[0]
        A=np.array([[2*(p[k]-p0[k]) for k in range(3)] for _,p,r in c[1:]],float)
        b=np.array([sum(p[k]**2-p0[k]**2 for k in range(3))-(r-r0) for _,p,r in c[1:]],float)
        if abs(np.linalg.det(A))<1: continue
        x=np.round(np.linalg.solve(A,b)).astype(int).tolist()
        ok=[i for i,p,r in S if sum((p[k]-x[k])**2 for k in range(3))==r]
        if len(ok)>=R['genuine_ranges'] and all(lo<=v<=hi for v in x): found[tuple(x)]=ok
    assert len(found)==1,{k:len(v) for k,v in found.items()}
    x,ok=found.popitem()
    bad=sorted(i for i,p,r in S if i not in ok)
    ans=csv(x)+'|'+','.join(badc)+'|'+','.join(bad); check_sha(d,ans); check_sha(R,ans); return ans

@reg('Spectrum Card')
def card(obs,q):
    import zlib
    c=obs['terminal-card.json']; A=c['alphabet']; C=c['nominal_frequency_candidates']
    tr,fs=wavdata(obs['training.wav']); rec,fs=wavdata(obs['recording.wav']); tr=tr[:,0]; rec=rec[:,0]
    K=c['training_symbols']; dur=len(tr)//len(K)
    nz=np.flatnonzero(np.abs(tr)>0); 
    ratio=dur/c['nominal_training_samples']
    freqs=np.array(C)/ratio; n=np.arange(max(len(rec),len(tr)))
    mk=lambda x: np.array([np.r_[0,np.cumsum(x*np.exp(-2j*np.pi*f*n[:len(x)]/fs))] for f in freqs])
    ct=mk(tr); code={}
    for k,s in enumerate(K):
        P=np.abs(ct[:,(k+1)*dur]-ct[:,k*dur]); i,j=sorted(np.argsort(P)[-2:].tolist()); code[i,j]=s
    assert len(code)==32
    cr=mk(rec); N=len(rec); ns=len(c['sync']); total=ns+c['payload_symbols']+7
    pairs=list(code); I=np.array([p[0] for p in pairs]); J=np.array([p[1] for p in pairs])
    lo,hi=c['start_interval']; cands=[]
    for delta in c['actual_duration_delta_candidates']:
        for short in {dur-delta,dur-delta//2,dur,round(dur-delta/2)}:
            for first in (0,1):
                durs=np.array([short+delta*((first+i)%2) for i in range(total)]); off=np.r_[0,np.cumsum(durs)]
                for s in range(lo,hi+1):
                    if s+off[-1]>N: break
                    # quick score on the sync only
                    sc=0
                    for k,ch in enumerate(c['sync']):
                        P=np.abs(cr[:,s+off[k+1]]-cr[:,s+off[k]])**2/durs[k]
                        pr=pairs[[code[p] for p in pairs].index(ch)]; sc+=P[pr[0]]+P[pr[1]]
                    cands.append((sc,s,delta,short,first))
    cands.sort(reverse=True)
    for sc,s,delta,short,first in cands[:3000]:
        durs=[short+delta*((first+i)%2) for i in range(total)]; off=np.r_[0,np.cumsum(durs)]
        P=np.abs(cr[:,s+off[1:]]-cr[:,s+off[:-1]])**2
        txt=''.join(code[pairs[int(v)]] for v in np.argmax(np.sqrt(P[I])+np.sqrt(P[J]),axis=0))
        msg=txt[ns:-7]; crc=0
        for ch in txt[-7:]: crc=crc*32+A.index(ch)
        if txt[:ns]==c['sync'] and crc==zlib.crc32(msg.encode()):
            inv={v:k for k,v in code.items()}
            return msg+'|'+','.join('%d/%d'%(C[inv[ch][0]],C[inv[ch][1]]) for ch in A)
    raise AssertionError((dur,cands[:3]))

@reg('Eight-Lane Stegogram')
def stego8(obs,q):
    d=obs['observations.json']; P=d['probes']; T=[]
    for j in range(8):
        sc=sorted(((sum(((l>>i)&1)^k==((ph>>j)&1) for l,ph in P),i,k) for i in range(8) for k in (0,1)),reverse=True)
        T.append(sc[0][1:])
    assert len({i for i,k in T})==8,T
    nib=[]
    for ph in d['channel']:
        l=0
        for j,(i,k) in enumerate(T): l|=(((ph>>j)&1)^k)<<i
        w=[(l>>p)&1 for p in range(7)]
        s=0
        for p in range(7):
            if w[p]: s^=p+1
        if s: w[s-1]^=1
        nib.append(w[2]<<3|w[4]<<2|w[5]<<1|w[6])
    ans=bytes(a<<4|b for a,b in zip(nib[::2],nib[1::2])).decode(); check_sha(d,ans); return ans

@reg('Signed Road Register')
def road(obs,q):
    import hashlib
    d=obs['observations.json']; E=d['constraints']; V=sorted({e[0] for e in E}|{e[1] for e in E}); rng=random.Random(1)
    for _ in range(100000):
        es=E[:]; rng.shuffle(es); par={v:(v,0) for v in V}
        def find(v):
            p,w=par[v]
            if p==v: return v,0
            r,w2=find(p); par[v]=(r,w+w2); return r,w+w2
        for a,b,dl in es:
            ra,wa=find(a); rb,wb=find(b)
            if ra!=rb: par[rb]=(ra,wa+dl-wb)
        pos={v:find(v)[1] for v in V}
        if len({find(v)[0] for v in V})==1 and sum(pos[b]-pos[a]!=dl for a,b,dl in E)<=6:
            for sign in (1,-1):
                ans=','.join(sorted(V,key=lambda v:sign*pos[v]))
                if hashlib.sha256(ans.encode()).hexdigest()==d['answer_sha256']: return ans
            raise AssertionError('order')
    raise AssertionError('no tree')

@reg('Erased Stripes')
def stripes(obs,q):
    import zlib, hashlib
    d=obs['card.json']; nl=d['data_lanes']; bs=d['block_bytes']; S={}
    for k,v in obs.items():
        if k.startswith('shards/'):
            b=raw(v); body,crc=b[:-4],int.from_bytes(b[-4:],'big')
            if zlib.crc32(body)==crc: S.setdefault(int.from_bytes(body[:2],'big'),{})[body[2]]=body[3:3+bs]
    out=b''
    for s in sorted(S):
        L=S[s]
        miss=[i for i in range(nl) if i not in L]
        if miss:
            assert len(miss)==1
            x=bytearray(bs)
            for i,blk in L.items():
                for j in range(bs): x[j]^=blk[j]
            L[miss[0]]=bytes(x)
        out+=b''.join(L[i] for i in range(nl))
    data=out[:d['size']]
    assert hashlib.sha256(data).hexdigest()==d['archive_sha256']
    return data[256:304].decode()

@reg('Adjacent Powers')
def adjacent(obs,q):
    d=obs['observations.json']; p={m:o for _,m,o in d['probes']}; inv={v:k for k,v in p.items()}
    assert len(inv)==43
    ans=csv(inv[t] for t in d['target']); check_sha(d,ans); return ans

@reg('Two Half-Rounds')
def half(obs,q):
    import hashlib
    d=obs['observations.json']
    for swap in (0,1):
        sp=lambda v:(v&15,v>>4) if swap else (v>>4,v&15)
        F={};G={};ok=True
        for x,y in d['probes']:
            L,R=sp(x); L2,R2=sp(y)
            ok&=F.setdefault(R,L^L2)==L^L2 and G.setdefault(L2,R^R2)==R^R2
        if not ok: continue
        out=[]
        for y in d['target']:
            L2,R2=sp(y); R=R2^G[L2]; L=L2^F[R]; out.append((R<<4|L) if swap else (L<<4|R))
        s=bytes(out).decode('latin1'); check_sha(d,s); return s
    raise AssertionError('halfrounds')

@reg('Projective Alphabet')
def projective(obs,q):
    d=obs['observations.json']; p=d['p']; P=d['probes']; rng=random.Random(1)
    def app(M,x):
        a,b,c,e=M
        n,dn=(a,c) if x==p else ((a*x+b)%p,(c*x+e)%p)
        n%=p; dn%=p
        return p if dn==0 else n*pow(dn,-1,p)%p
    def row(x,y):
        X,W=(1,0) if x==p else (x,1); Y,V=(1,0) if y==p else (y,1)
        return [V*X,V*W,-Y*X,-Y*W]
    for _ in range(20000):
        s=rng.sample(P,3); sol=solve_mod([row(x,y) for x,y in s],[0,0,0],p)
        if not sol or len(sol[1])!=1: continue
        M=sol[1][0]
        if (M[0]*M[3]-M[1]*M[2])%p and sum(app(M,x)==y for x,y in P)>=len(P)-9: break
    else: raise AssertionError('mobius')
    inv={app(M,x):x for x in range(p+1)}
    s=bytes(inv[y] for y in d['target']).decode('latin1'); check_sha(d,s); return s

@reg('Phase Mesh')
def mesh(obs,q):
    from collections import Counter
    d=obs['phase-mesh.json']; p=d['modulus']; V=d['nodes']; a0,v0=d['anchor']
    D={}
    for r in d['readings']: D[r['a'],r['b']]=r['delta']; D[r['b'],r['a']]=(-r['delta'])%p
    ph={a0:v0}
    for v in V:
        if v!=a0: ph[v]=(v0+Counter([D[a0,v]]*1+[(D[a0,w]+D[w,v])%p for w in V if w not in (a0,v)]).most_common(1)[0][0])%p
    for _ in range(30):
        for v in V:
            if v!=a0: ph[v]=Counter((ph[w]+D[w,v])%p for w in V if w!=v).most_common(1)[0][0]
    bad=sorted(r['id'] for r in d['readings'] if (ph[r['b']]-ph[r['a']])%p!=r['delta'])
    assert len(bad)==int(d['faults']),len(bad)
    ans=csv(ph[v] for v in V)+'|'+','.join(bad); check_sha(d,ans); return ans

@reg('Nonlinear Parity')
def nonlinear(obs,q):
    import zlib
    d=obs['logic-samples.json']; ex=d['examples']; rng=random.Random(1)
    mon=[0]+[1<<i for i in range(8)]+[(1<<i)|(1<<j) for i,j in itertools.combinations(range(8),2)]
    feat=lambda x:sum(1<<k for k,m in enumerate(mon) if x&m==m)
    Fx=[feat(x) for x,y in ex]; table=[0]*256
    for bit in range(8):
        Y=[(y>>bit)&1 for x,y in ex]; best=(-1,None); since=0
        for trial in range(400000):
            order=rng.sample(range(len(ex)),len(ex)); piv={}
            for i in order:
                m,r=Fx[i],Y[i]
                while m:
                    h=m.bit_length()-1
                    if h in piv: m^=piv[h][0]; r^=piv[h][1]
                    else: piv[h]=(m,r); break
                if len(piv)==len(mon): break
            sol=0
            for h in sorted(piv):
                m,r=piv[h]; sol|=(r^(bin(m&sol&~(1<<h)).count('1')&1))<<h
            score=sum((bin(f&sol).count('1')&1)==y for f,y in zip(Fx,Y))
            since+=1
            if score>best[0]: best=(score,sol); since=0
            if best[0]>len(ex)*0.75 and since>300: break
        for x in range(256): table[x]|=(bin(feat(x)&best[1]).count('1')&1)<<bit
    assert len(set(table))==256,'not a permutation'
    inv={y:x for x,y in enumerate(table)}
    msg=bytes(inv[c] for c in d['ciphertext'])
    assert zlib.crc32(msg)==int(d['crc32'])
    ans=msg.decode()+'|'+bytes(table).hex(); check_sha(d,ans); return ans

@reg('Three-Plane Watermark')
def watermark(obs,q):
    import base64
    d=obs['observations.json']; W=d['width']; b=base64.b64decode(d['rgb'])
    bits=[]
    for x,y in d['fiducials']:
        i=(y*W+x)*3; bits.append((b[i]^b[i+1]^b[i+2])&1)
    s=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,len(bits)-7,8)).decode('latin1')
    check_sha(d,s); return s

@reg('Textile Codec')
def textile(obs,q):
    import zlib, hashlib
    from collections import Counter
    c=obs['archive-card.json']; k=obs['codec-calibration.json']
    table=[None]*len(k['possible_characters'])
    for w in k['witnesses']:
        ch,n=Counter(w['observations']).most_common(1)[0]; assert n>=3; table[w['index']]=ch
    assert None not in table and len(set(table))==len(table)
    blocks={}
    for name,v in obs.items():
        if not name.startswith('weaves/'): continue
        b=raw(v); crc=int.from_bytes(b[:4],'big'); size=int.from_bytes(b[4:6],'big'); parent=b[6]; run=b[7:]
        t=table[:]; L=[]; ok=len(run)%2==0
        for cnt,idx in zip(run[::2],run[1::2]):
            if not cnt or idx>=len(t): ok=False; break
            for _ in range(cnt):
                ch=t.pop(idx); t.insert(0,ch); L.append(ch)
        if not ok or len(L)!=size: continue
        order=sorted(range(size),key=lambda i:(L[i],i))
        for row in range(size):
            i=row; out=bytearray()
            for _ in range(size): i=order[i]; out.append(L[i])
            if zlib.crc32(bytes(out))==crc: blocks[crc]=(bytes(out),parent); break
    chain=[]
    def back(crc,idx):
        data,parent=blocks[crc]
        if int(data[:2])!=idx: return None
        if idx==0: return [data]
        for p,(dd,_) in blocks.items():
            if p&255==parent and int(dd[:2])==int(data[:2])-1:
                r=back(p,idx-1)
                if r: return r+[data]
    parts=int(c['parts'])
    r=back(int(c['terminal_crc32']),parts-1)
    ans=b''.join(x[3:] for x in r).decode()
    assert hashlib.sha256(ans.encode()).hexdigest()==c['archive_sha256']
    return ans

@reg('Drifted Public Clocks')
def clocks(obs,q):
    from fractions import Fraction as Fr
    d=obs['observations.json']; ch={}
    for c,t,l in d['tie_points']: ch.setdefault(c,[]).append((t,l))
    F={}
    for c,P in ch.items():
        best=(0,None)
        for (x1,y1),(x2,y2),(x3,y3) in itertools.combinations(P,3):
            if len({x1,x2,x3})<3: continue
            a=(Fr(y3-y1,x3-x1)-Fr(y2-y1,x2-x1))/(x3-x2)
            if a.denominator!=1 or a<=0: continue
            b=Fr(y2-y1,x2-x1)-a*(x1+x2)
            if b.denominator!=1: continue
            a,b=int(a),int(b); cc=y1-a*x1*x1-b*x1
            n=sum(a*x*x+b*x+cc==y for x,y in P)
            if n>best[0]: best=(n,(a,b,cc))
            if n>len(P)*0.6: break
        F[c]=best[1]
    out=[]
    for c,l in d['targets']:
        a,b,cc=F[c]; sol=[t for t in range(100000) if a*t*t+b*t+cc==l]
        assert len(sol)==1,(c,l,sol); out.append(sol[0])
    ans=csv(out); check_sha(d,ans); return ans

@reg('Rotated Bit Bus')
def bitbus(obs,q):
    d=obs['observations.json']; P=d['probes']; T=[]
    for j in range(32):
        T.append(max((sum(((x>>i)&1)^k==((y>>j)&1) for x,y in P),i,k) for i in range(32) for k in (0,1))[1:])
    assert len({i for i,k in T})==32
    out=b''
    for y in d['target']:
        x=0
        for j,(i,k) in enumerate(T): x|=(((y>>j)&1)^k)<<i
        out+=x.to_bytes(4,'little')
    ans=out.decode(); check_sha(d,ans); return ans

@reg('Causal Order')
def causal(obs,q):
    import zlib
    d=obs['chronology.json']; E=d['events']; n=len(E); m=cp_model.CpModel()
    p={e:m.new_int_var(0,n-1,e) for e in E}; m.add_all_different(p.values())
    for a,b in d['precedence']: m.add(p[a]<p[b])
    for g in d['groups']:
        ms=sorted(g['members']); m.add(sum(p[e] for e in ms)==g['slot_sum']); m.add(sum((i+1)*p[e] for i,e in enumerate(ms))==g['weighted'])
    hits=[]
    class CB(cp_model.CpSolverSolutionCallback):
        def on_solution_callback(s):
            o=','.join(sorted(E,key=lambda e:s.value(p[e])))
            if zlib.crc32(o.encode())==int(d['order_crc32']): hits.append(o); s.stop_search()
    s=cp_model.CpSolver(); s.parameters.enumerate_all_solutions=True; s.parameters.max_time_in_seconds=300
    s.solve(m,CB()); assert hits,'no order'
    return hits[0]

@reg('Fragmented Seating')
def seating(obs,q):
    d=obs['seating.json']; N=d['names']; n=len(N); ix={v:i for i,v in enumerate(N)}
    def ok(P):
        for c in d['constraints']:
            a,b=P[ix[c['a']]],P[ix[c['b']]]; k=c['kind']; v=c['value']
            if k=='distance' and abs(a-b)!=v: return False
            if k=='parity' and abs(a-b)%2!=v: return False
            if k=='gap' and abs(a-b)<v: return False
            if k=='before' and not a<b: return False
        return True
    hits=[P for P in itertools.permutations(range(n)) if ok(P)]
    assert len(hits)==1,len(hits)
    ans=','.join(sorted(N,key=lambda e:hits[0][ix[e]])); check_sha(d,ans); return ans

@reg('Black Pendulum: Phantom Clock')
def pendulum(obs,q):
    from collections import Counter
    d=obs['sensor.json']; I=d['impulses']; T=len(I); hits=[]
    R=[(r['tick'],r['sensor']) for r in d['readings']]; need=len(R)-d['corrupt_count']
    xs=np.arange(d['initial_x_bounds'][0],d['initial_x_bounds'][1]+1); vs=np.arange(d['initial_v_bounds'][0],d['initial_v_bounds'][1]+1)
    X0,V0=[a.ravel() for a in np.meshgrid(xs,vs,indexing='ij')]
    for div in range(d['divisors'][0],d['divisors'][1]+1):
        x=X0.copy(); v=V0.copy()
        for u in I: v+=u-x//div; x+=v
        lo,hi=d['final_velocity_bounds']
        for i in np.flatnonzero((x==d['final_position'])&(v>=lo)&(v<=hi)):
            px,pv=int(X0[i]),int(V0[i]); tr=[px]
            for u in I: pv+=u-px//div; px+=pv; tr.append(px)
            for k in range(d['clock_shifts'][0],d['clock_shifts'][1]+1):
                for g in d['gain_options']:
                    for base in (0,1):   # record t after t updates (tr[t]) or 0-based tick (tr[t+1])
                        pos=lambda t:t+k+base
                        c=Counter(y-g*tr[pos(t)] for t,y in R if 0<=pos(t)<len(tr))
                        if not c: continue
                        b,n=c.most_common(1)[0]
                        if n>=need and d['bias_bounds'][0]<=b<=d['bias_bounds'][1]:
                            bad=sorted(t for t,y in R if not(0<=pos(t)<len(tr)) or y!=g*tr[pos(t)]+b)
                            if len(bad)==d['corrupt_count']:
                                hits.append(csv([int(X0[i]),int(V0[i]),div,int(v[i]),k,g,b])+'|'+csv(bad))
    hits=list(dict.fromkeys(hits))
    import hashlib
    for h in hits:
        if hashlib.sha256(h.encode()).hexdigest()==d.get('answer_sha256'): return h
    assert hits,'none'
    return hits if len(hits)>1 else hits[0]

@reg('Sealed Cargo')
def cargo(obs,q):
    d=obs['cargo.json']; w=d['weights']; cap=d['capacity']; n=len(w)
    bad={frozenset(p) for p in d['incompatibilities']}
    def fits(S): return sum(w[i] for i in S)<=cap and not any(frozenset(p) in bad for p in itertools.combinations(S,2))
    def subsets(first,rest):
        def rec(cur,start):
            yield cur
            for j in range(start,len(rest)):
                c=cur+[rest[j]]
                if fits(c): yield from rec(c,j+1)
        yield from rec([first],0)
    from functools import lru_cache
    @lru_cache(None)
    def best(rem):
        if not rem: return (0,())
        res=None
        for S in subsets(rem[0],rem[1:]):
            c,tail=best(tuple(i for i in rem if i not in S))
            v=(c+1,(tuple(S),)+tail)
            if res is None or v<res: res=v
        return res
    c,bins=best(tuple(range(n)))
    ans='%d|'%c+';'.join(csv(b) for b in bins); check_sha(d,ans); return ans

@reg('Packed Oracle')
def oracle(obs,q):
    d=obs['assembler-fixtures.json']; FX=d['fixtures']; need=len(FX)-int(d['faults'])
    order=[];masks=[]
    for j in range(3):
        best=max((sum(f['logical'][i]^m==bytes.fromhex(f['packed'])[j] for f in FX),i,m) for i in range(3) for m in range(256))
        assert best[0]>=need; order.append(best[1]); masks.append(best[2])
    def decode(b):
        out=[]
        for k in range(0,len(b),3):
            l=[0,0,0]
            for j in range(3): l[order[j]]=b[k+j]^masks[j]
            out.append(l)
        return out
    t=obs['compound-traces.json']
    TR=[(bytes.fromhex(x['before']),decode(bytes.fromhex(x['packed_stream'])),bytes.fromhex(x['exported_after'])) for x in t['traces']]
    ops=sorted({f['logical'][0] for f in FX}|{i[0] for _,p,_ in TR for i in p})
    ops=[o for o in ops if any(i[0]==o for _,p,_ in TR for i in p)]
    assert len(ops)==7,ops
    names=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
    def step(r,n,a,b,inv=False):
        a%=16
        if n=='XOR': r[a]^=b
        elif n=='ADD': r[a]=(r[a]+(-b if inv else b))&255
        elif n=='ROL':
            s=b%8
            if inv: s=(8-s)%8
            r[a]=((r[a]<<s)|(r[a]>>(8-s)))&255
        elif n=='SWAP': c=b%16; r[a],r[c]=r[c],r[a]
        elif n=='MIX': assert not inv or a!=b%16; r[a]=(r[a]+(-r[b%16] if inv else r[b%16]))&255
        elif n=='MUL': m=b|1; r[a]=r[a]*(pow(m,-1,256) if inv else m)&255
        else: assert not inv or a!=b%16; r[a]^=r[b%16]
    hits=[]
    for mp in itertools.permutations(names):
        M=dict(zip(ops,mp)); cand=[set(range(16)) for _ in range(16)]
        for before,prog,exp in TR:
            r=list(before)
            for o,a,b in prog: step(r,M[o],a,b)
            for j in range(16): cand[j]={i for i in cand[j] if r[i]==exp[j]}
            if not all(cand): break
        else:
            if all(len(c)==1 for c in cand): hits.append((M,[next(iter(c)) for c in cand]))
            else: print('ambiguous export',cand)
    assert len(hits)==1,len(hits)
    M,perm=hits[0]
    exp=bytes.fromhex(obs['terminal.json']['exported']); r=[0]*16
    for j,i in enumerate(perm): r[i]=exp[j]
    for o,a,b in reversed(decode(raw(obs['program.bin']))): step(r,M[o],a,b,True)
    ans=bytes(r).hex()+'|'+csv(order)+'|'+csv(masks)+'|'+csv(perm)+'|'+','.join('%d:%s'%(o,M[o]) for o in ops)
    check_sha(d,ans); return ans

@reg('Twofold Inventory')
def inventory(obs,q):
    d=obs['inventory.json']; it=d['items']; m=cp_model.CpModel()
    x=[m.new_bool_var('') for _ in it]
    m.add(sum(int(i['mass'])*v for i,v in zip(it,x))==int(d['total_mass']))
    m.add(sum(int(i['flux'])*v for i,v in zip(it,x))==int(d['total_flux']))
    for c,n in enumerate(d['class_counts']): m.add(sum(v for i,v in zip(it,x) if i['class']==c)==n)
    s=cpsolve(m,x,limit=900)
    ans=','.join(sorted(i['id'] for i,v in zip(it,s) if v)); check_sha(d,ans); return ans

@reg('Quadrature Watermark')
def quadrature(obs,q):
    d=obs['observations.json']; B=d['bins']; N=d['block_samples']; A=d['alphabet']
    def sym(x):
        out=[]
        for i in range(0,len(x),N):
            sp=np.abs(np.fft.rfft(np.array(x[i:i+N],float))); v=sp[B]; o=np.argsort(v)[::-1]
            out.append(frozenset([B[o[0]]]+([B[o[1]]] if v[o[1]]>0.5*v[o[0]] else [])))
        return out
    tab={s:A[i] for i,s in enumerate(sym(d['pilot']))}; assert len(tab)==32,len(tab)
    ans=''.join(tab[s] for s in sym(d['target'])); check_sha(d,ans); return ans

@reg('Archive of Echoes: Broken Directory')
def echoes(obs,q):
    import zlib, hashlib, struct
    c=obs['directory-card.json']; n=int(c['blocks']); blocks=[]
    for k,v in obs.items():
        if not k.startswith('fragments/'): continue
        b=raw(v)
        for rev in 'AB':
            if rev=='A': par,o,ln,crc=struct.unpack('<BBHI',b[:8])
            else: crc,o,par,ln=struct.unpack('>IBBH',b[:8])
            if len(b)-8!=ln or ln%2: continue
            key=(par^(o*29))&255; p=bytes(x^key for x in b[8:]); out=bytearray(); ok=True
            for a,bb in zip(p[::2],p[1::2]):
                cnt,val=(a,bb) if rev=='A' else (bb,a)
                if not cnt: ok=False; break
                out+=bytes([val])*cnt
            if not ok: continue
            prev=0; plain=bytearray()
            for x in out: prev^=x; plain.append(prev)
            if zlib.crc32(bytes(plain))==crc: blocks.append((crc,o,par,bytes(plain)))
    blocks=list(dict.fromkeys(blocks))
    def back(b,i):
        crc,o,par,plain=b
        if o!=i%8: return
        if i==0:
            if par==0: yield [plain]
            return
        for p in blocks:
            if p[0]&255==par:
                for r in back(p,i-1): yield r+[plain]
    for t in blocks:
        if t[0]==int(c['terminal_crc32']):
            for r in back(t,n-1):
                data=b''.join(r)
                if hashlib.sha256(data).hexdigest()==c['archive_sha256']: return data.decode()
    raise AssertionError(len(blocks))

@reg('Frozen Recurrence')
def recurrence(obs,q):
    d=obs['recurrence.json']; p=d['modulus']; k=d['order']; TR=d['traces']; rng=random.Random(1)
    nxt=lambda c,s:sum(a*b for a,b in zip(c,s[::-1][:k]))%p
    def run(c,seed,n):
        s=list(seed)
        for _ in range(n): s.append(nxt(c,s))
        return s
    for _ in range(3000):
        sub=rng.sample(TR,k)
        r=solve_mod([t[:k][::-1] for t in sub],[t[k] for t in sub],p)
        if not r or r[1]: continue
        c=r[0]
        if sum(nxt(c,t[:k])==t[k] for t in TR)<len(TR)*0.6: continue
        if all(sum(a!=b for a,b in zip(run(c,t[:k],len(t)-k),t))==1 for t in TR):
            fc=run(c,d['terminal_seed'],d['forecast_count'])[k:]
            ans=csv(c)+'|'+csv(fc); check_sha(d,ans); return ans
    raise AssertionError('no recurrence %d'%len(TR))

@reg('Cold Constellation: Twin Plates')
def constellation(obs,q):
    from scipy.spatial import cKDTree
    S=obs['catalog.json']['stars']; P=obs['plate.json']
    ids=[s[0] for s in S]; XY=np.array([complex(s[1],s[2]) for s in S]); ix={v:i for i,v in enumerate(ids)}
    det=np.array([complex(*v) for v in P['detected_stars']]); fid=np.array([complex(*v) for v in P['fiducials']])
    cand=np.array([ix[v] for v in P['possible_fiducial_ids']]); lo,hi=P['scale_bounds']; tol=P['matching_tolerance']
    pts=np.r_[det,fid]; tree=cKDTree(np.c_[pts.real,pts.imag]); det_tree=cKDTree(np.c_[det.real,det.imag])
    best=None
    for refl in (False,True):
        Z=XY.conj() if refl else XY; C=Z[cand]
        for i,j in itertools.combinations(range(5),2):
            a=(fid[i]-fid[j])/(C[:,None]-C[None,:]+np.eye(len(C)))
            sel=(np.abs(a)>=lo*0.99)&(np.abs(a)<=hi*1.01)&~np.eye(len(C),dtype=bool)
            for u,v in zip(*np.nonzero(sel)):
                m=a[u,v]; t=fid[i]-m*C[u]
                others=[f for f in range(5) if f not in (i,j)]
                mapped=m*C+t
                if all(np.abs(mapped-fid[f]).min()<=tol*3 for f in others):
                    allm=m*Z+t
                    dist,_=det_tree.query(np.c_[allm.real,allm.imag])
                    sc=(dist<=tol*3).sum()
                    if best is None or sc>best[0]: best=(sc,refl,m,t)
    sc,refl,m,t=best; Z=XY.conj() if refl else XY
    for _ in range(10):      # least-squares refinement on the matches
        mp=m*Z+t; dist,nn=det_tree.query(np.c_[mp.real,mp.imag]); sel=dist<=tol*2
        src=np.r_[Z[sel],Z[[cand[np.abs(mp[cand]-f).argmin()] for f in fid]]]; dst=np.r_[det[nn[sel]],fid]
        A=np.c_[src,np.ones(len(src))]; m,t=np.linalg.lstsq(A,dst,rcond=None)[0]
    mp=m*Z+t; dist,nn=det_tree.query(np.c_[mp.real,mp.imag]); gen=[ids[i] for i in np.flatnonzero(dist<=tol)]
    fi=[ids[cand[np.abs(mp[cand]-f).argmin()]] for f in fid]
    n=P['genuine_stars']
    assert len(gen) in (n,n+5),(len(gen),len(set(gen)-set(fi)),sc)
    if len(gen)==n+5: gen=[g for g in gen if g not in fi]
    return ','.join(sorted(gen))+'|'+','.join(sorted(fi))

@reg('Reversible Loom')
def loom(obs,q):
    d=obs['loom.json']; W=d['width']; M=(1<<W)-1
    rotl=lambda x,r:((x<<r)|(x>>(W-r)))&M
    def F(B,rule):
        L=rotl(B,1); R=rotl(B,W-1); out=0
        for n in range(8):
            if rule>>n&1:
                out|=(L if n&4 else ~L)&(B if n&2 else ~B)&(R if n&1 else ~R)
        return out&M
    hits=[]
    for rule in range(256):
        rs=set(range(W))
        for c in d['calibration']:
            A,B=c['initial']
            for _ in range(c['steps']): A,B=B,A^F(B,rule)
            rs={r for r in rs if [rotl(A,r),rotl(B,r)]==c['exported']}
            if not rs: break
        hits+=[(rule,r) for r in rs]
    assert len(hits)==1,hits
    rule,r=hits[0]
    out=[]
    for rr,shown in ((r,r),(r,(W-r)%W)):
        A,B=[rotl(v,(W-rr)%W) for v in d['exported_terminal']]
        for _ in range(d['main_steps']): A,B=B^F(A,rule),A
        out.append(csv([rule,shown,A,B]))
    return out

@reg('Quiet Carrier: Overlapping Frames')
def carrier(obs,q):
    import zlib
    d=obs['receiver.json']; x=np.frombuffer(raw(obs['capture.i16']),'<i2').astype(float)
    pil=np.frombuffer(raw(obs['pilot.i16']),'<i2')
    runs=np.diff(np.r_[0,np.flatnonzero(np.diff(np.sign(pil)))+1,len(pil)])
    base=int(runs.min()); long=np.flatnonzero(runs==base+1)+1; p=int(long[0]); assert all(v%p==0 for v in long)
    sync=[1 if c=='1' else -1 for c in d['sync']]; codes=d['chip_candidates']; C=len(codes[0])
    nbits=len(sync)+d['payload_bytes']*2*7
    rep=np.array([base+(1 if (n+1)%p==0 else 0) for n in range(nbits*C)]); off=np.r_[0,np.cumsum(rep)]
    def wave_(code,bits):
        chips=(np.array(bits)[:,None]*np.array(code)).ravel(); return np.repeat(chips,rep[:len(chips)]).astype(float)
    lo,hi=d['start_interval']
    def search(sig):
        best=[]
        for ci,code in enumerate(codes):
            w=wave_(code,sync)
            cor=np.correlate(sig[lo:hi+len(w)],w,'valid')
            s=int(np.argmax(np.abs(cor))); best.append((abs(cor[s])/len(w),ci,s+lo,1 if cor[s]>0 else -1))
        return max(best)
    def demod(sig,ci,s,pol):
        code=np.array(codes[ci]); chips=np.add.reduceat(sig[s:s+off[-1]],off[:-1])
        soft=chips.reshape(nbits,C)@code*pol
        return soft
    def decode(soft):
        bits=(soft[len(sync):]>0).astype(int).tolist(); n=d['payload_bytes']*2; data=[]
        for r in range(n):
            w=[bits[c*n+r] for c in range(7)]; s=0
            for i in range(7):
                if w[i]: s^=i+1
            if s: w[s-1]^=1
            data+=[w[2],w[4],w[5],w[6]]
        return bytes(int(''.join(map(str,data[i:i+8])),2) for i in range(0,len(data),8))
    res=x.copy(); frames=[]
    for it in range(2):
        sc,ci,s,pol=search(res); soft=demod(res,ci,s,pol); frames.append((ci,s,pol))
        bits=[1 if v>0 else -1 for v in soft]; w=wave_(codes[ci],bits)*pol
        amp=np.dot(res[s:s+len(w)],w)/len(w); res[s:s+len(w)]-=amp*w
    got=[]
    for k,(ci,s,pol) in enumerate(frames):
        sig=x.copy()
        ci2,s2,pol2=frames[1-k]
        for _ in range(3):   # cancel the other frame, then decode this one
            soft2=demod(sig if _==0 else x-own,ci2,s2,pol2)
            w=wave_(codes[ci2],[1 if v>0 else -1 for v in soft2])*pol2
            other=np.zeros_like(x); other[s2:s2+len(w)]=w*(np.dot((x if _==0 else x-own)[s2:s2+len(w)],w)/len(w))
            soft=demod(x-other,ci,s,pol)
            w1=wave_(codes[ci],[1 if v>0 else -1 for v in soft])*pol
            own=np.zeros_like(x); own[s:s+len(w1)]=w1*(np.dot((x-other)[s:s+len(w1)],w1)/len(w1))
            b=decode(soft); got.append(b)
    for b in got:
        if zlib.crc32(b[:32])==int.from_bytes(b[32:36],'big'): return b[:32].decode()
    raise AssertionError((base,p,frames,got[:2]))

@reg('Residue Chronicle')
def residue(obs,q):
    import hashlib
    d=obs['captures.json']; cal=obs['channel-calibration.json']; res={}
    cap={r['channel']:r['captured'] for r in d['records']}
    for c in cal['channels']:
        p=c['modulus']; V=c['test_vectors']; need=len(V)-cal['faults_per_channel']
        for (x1,y1),(x2,y2) in itertools.combinations(V,2):
            if (x1-x2)%p==0: continue
            g=(y1-y2)*pow(x1-x2,-1,p)%p; b=(y1-g*x1)%p
            if g and sum((g*x+b)%p==y for x,y in V)>=need: break
        res[c['channel']]=(p,(cap[c['channel']]-b)*pow(g,-1,p)%p)
    ids=sorted(res); lim=1<<int(d['bit_limit']); rng=random.Random(1)
    for _ in range(200000):
        rng.shuffle(ids); M=1; X=0
        for c in ids:
            p,r=res[c]; X+=M*((r-X)*pow(M,-1,p)%p); M*=p
            if M>=lim<<12: break
        if X<lim and hashlib.sha256(X.to_bytes(19,'big')).hexdigest()==d['sha256']:
            bad=sorted(c for c in ids if X%res[c][0]!=res[c][1]); assert len(bad)==d['faults']
            return '%d|'%X+','.join(bad)
    raise AssertionError('crt')

@reg('Balanced Severance')
def severance(obs,q):
    d=obs['partition.json']; n=d['vertices']; k=d['left_size']
    L=np.array([(0,)+c for c in itertools.combinations(range(1,n),k-1)])
    S=np.zeros((len(L),n),bool); S[np.arange(len(L))[:,None],L]=True
    for g in d['quotas']: 
        keep=S[:,g['vertices']].sum(1)==g['left_count']; S=S[keep]; L=L[keep]
    cost=sum(w*(S[:,a]^S[:,b]).astype(np.int64) for a,b,w in d['edges'])
    i=int(np.argmin(cost))   # combinations are generated in lexicographic order
    ans='%d|'%cost[i]+csv(L[i].tolist()); check_sha(d,ans); return ans

@reg('Clockwork Oracle: Scrambled Register Bus')
def clockwork(obs,q):
    t=obs['calibration.json']; pr=obs['program.json']; n=t['registers']
    TR=[(bytes.fromhex(x['before']),x['instructions'],bytes.fromhex(x['exported_after'])) for x in t['compound_traces']]
    ops=sorted({i[0] for _,p,_ in TR for i in p}); assert len(ops)==7
    names=['XOR','ADD','ROL','SWAP','MIX','MUL','XORMIX']
    def step(r,m,a,b,inv=False):
        if m=='XOR': r[a]^=b
        elif m=='ADD': r[a]=(r[a]+(-b if inv else b))&255
        elif m=='ROL':
            s=b%8
            if inv: s=(8-s)%8
            r[a]=((r[a]<<s)|(r[a]>>(8-s)))&255
        elif m=='SWAP': r[a],r[b]=r[b],r[a]
        elif m=='MIX': r[a]=(r[a]+(-r[b] if inv else r[b]))&255
        elif m=='MUL': k=b|1; r[a]=r[a]*(pow(k,-1,256) if inv else k)&255
        else: r[a]^=r[b]
    hits=[]
    for mp in itertools.permutations(names):
        M=dict(zip(ops,mp)); cand=[set(range(n)) for _ in range(n)]
        for before,prog,exp in TR:
            r=list(before)
            try:
                for o,a,b in prog: step(r,M[o],a,b)
            except IndexError: break
            for j in range(n): cand[j]={i for i in cand[j] if r[i]==exp[j]}
            if not all(cand): break
        else:
            assert all(len(c)==1 for c in cand),cand
            hits.append((M,[next(iter(c)) for c in cand]))
    assert len(hits)==1,len(hits)
    M,perm=hits[0]; r=[0]*n
    for j,i in enumerate(perm): r[i]=bytes.fromhex(pr['exported_terminal'])[j]
    for o,a,b in reversed(pr['instructions']): step(r,M[o],a,b,True)
    ans=bytes(r).hex()+'|'+csv(perm)+'|'+','.join('%d:%s'%(o,M[o]) for o in ops)
    check_sha(t,ans); check_sha(pr,ans); return ans

@reg('Composite Register')
def composite(obs,q):
    d=obs['observations.json']; p=d['p']; P=d['probes']; n=len(P[0][0]); rng=random.Random(1); rows=[]
    for i in range(n):
        for _ in range(20000):
            s=rng.sample(P,n+1)
            r=solve_mod([x+[1] for x,y in s],[y[i] for x,y in s],p)
            if r and not r[1] and sum((sum(a*b for a,b in zip(r[0],x+[1])))%p==y[i] for x,y in P)>=len(P)-5: break
        else: raise AssertionError('affine')
        rows.append(r[0])
    out=[]
    for blk in d['target']:
        x=solve_mod([r[:n] for r in rows],[(y-r[n])%p for r,y in zip(rows,blk)],p)[0]; out+=x
    ans=bytes(out).rstrip(b'\0').decode(); check_sha(d,ans); return ans

@reg('Feedback Cell')
def cell(obs,q):
    d=obs['observations.json']; p=d['p']; P=d['probes']
    best=None
    for r1,r2 in itertools.combinations(P,2):
        s=solve_mod([r1[:2],r2[:2]],[r1[2],r2[2]],p)
        if s and not s[1]:
            a,b=s[0]; n=sum((a*x+b*u)%p==y for x,u,y in P)
            if not best or n>best[0]: best=(n,a,b)
            if n>len(P)*0.7: break
    _,a,b=best; v=int(d['terminal'])
    for u in reversed(d['inputs']): v=(v-b*u)*pow(a,-1,p)%p
    ans=str(v); check_sha(d,ans); return ans

@reg('Residue Mirror')
def rmirror(obs,q):
    import hashlib
    d=obs['observations.json']; M=1; X=0; multi=[]
    for p,s,pr,a,b,t1,t2 in d['rows']:
        v=[v for v in range(p) if (v*v-s*v+pr)%p==0]
        good=[x for x in v if (a*x*x+b*x)%p==t1 and (x**3+3*x+5)%p==t2]
        if len(good)!=1: multi.append(len(good)); continue
        X+=M*((good[0]-X)*pow(M,-1,p)%p); M*=p
    ans=str(X); assert X<2**105 and M>2**105,(multi,M.bit_length(),X.bit_length())
    check_sha(d,ans); return ans

@reg('Chirp Alphabet')
def chirp(obs,q):
    d=obs['observations.json']; A=d['alphabet']; p=np.array(d['pilot'],float); r=np.array(d['recording'],float)
    L=len(p)//32; assert L*32==len(p) and len(r)%L==0
    n=np.arange(L); Q=[np.linalg.qr(np.c_[np.cos(ph),np.sin(ph)])[0] for ph in (2*np.pi*(14*n/L+k*n*n/(2*L*L)) for k in range(-16,17))]
    slope=lambda x:max(range(33),key=lambda i:((Q[i].T@x)**2).sum())-16
    tab={slope(p[i*L:(i+1)*L]):A[i] for i in range(32)}; assert len(tab)==32
    ans=''.join(tab[slope(r[i:i+L])] for i in range(0,len(r),L)); check_sha(d,ans); return ans

@reg('Latent Channel')
def latent(obs,q):
    d=obs['automaton.json']; S=d['states']; T=d['transition_cost']; E=d['emission_cost']; O=d['observations']; n=len(S); N=len(O)
    INF=10**12; V=[[INF]*n for _ in range(N+1)]      # V[t][prev] = best cost of the rest
    V[N]=[0 if s==d['terminal'] else INF for s in range(n)]
    for t in range(N-1,-1,-1):
        V[t]=[min(T[s][j]+E[j][O[t]]+V[t+1][j] for j in range(n)) for s in range(n)]
    s=d['start']; path=''
    for t in range(N):
        s=next(j for j in range(n) if T[s][j]+E[j][O[t]]+V[t+1][j]==V[t][s]); path+=S[s]
    ans='%d|%s'%(V[0][d['start']],path); check_sha(d,ans); return ans

@reg('Reordered Alphabet')
def b32(obs,q):
    import base64, zlib, hashlib
    d=obs['card.json']; recs_=obs['records.json']; canon=d['canonical_alphabet']; m={}
    for e in d['examples']:
        std=base64.b32encode(bytes.fromhex(e['raw'])).decode().rstrip('=')
        for a,b in zip(e['encoded'],std): assert m.setdefault(a,b)==b
    if isinstance(recs_,dict): recs_=recs_.get('records',recs_)
    good={r['order']:r['content'] for r in recs_ if zlib.crc32(r['content'].encode())==r['crc32']}
    text=''.join(good[k] for k in sorted(good))
    missing=sorted(set(text)-set(m)); assert len(missing)<=4,missing
    free=[c for c in canon if c not in m.values()]
    for perm in itertools.permutations(free,len(missing)):
        t={**m,**dict(zip(missing,perm))}
        s=''.join(t[c] for c in text); s+='='*(-len(s)%8)
        data=base64.b32decode(s)[:d['size']]
        if hashlib.sha256(data).hexdigest()==d['archive_sha256']: return data[256:304].decode()
    raise AssertionError('b32')

@reg('Subset Transcript')
def subset(obs,q):
    d=obs['observations.json']; w=d['weights']; n=len(w); h=n//2
    def half(lo,hi):
        out=[(0,0,0,0)]
        for i in range(lo,hi): out+=[(s+w[i],c+1,t+(i+1)**3,m|1<<i) for s,c,t,m in out]
        return out
    R={}
    for s,c,t,m in half(h,n): R[s,c,t]=m
    S,T=int(d['sum']),int(d['check'])
    hits=[m|R[S-s,15-c,T-t] for s,c,t,m in half(0,h) if (S-s,15-c,T-t) in R]
    assert len(hits)==1
    ans=csv(i for i in range(n) if hits[0]>>i&1); check_sha(d,ans); return ans

@reg('Prism Matrix')
def prism(obs,q):
    import zlib
    d=obs['calibration.json']; c=obs['capture.json']; p=int(d['modulus']); L=d['channel_labels']
    perm=[]
    for j in range(6):
        sc=max((sum(e['exported'][j]==e['canonical'][i] for e in L),i) for i in range(6)); perm.append(sc[1])
    assert len(set(perm))==6
    canon=lambda v:[v[perm.index(i)] for i in range(6)]
    S=[(s['id'],s['stimulus'],canon(s['exported'])) for s in d['samples']]; rng=random.Random(1); rows=[]
    for i in range(6):
        for _ in range(50000):
            sub=rng.sample(S,7); r=solve_mod([x+[1] for _,x,y in sub],[y[i] for _,x,y in sub],p)
            if r and not r[1] and sum((sum(a*b for a,b in zip(r[0],x+[1])))%p==y[i] for _,x,y in S)>=len(S)-d['sample_faults']: break
        else: raise AssertionError('affine')
        rows.append(r[0])
    enc=lambda x:[(sum(a*b for a,b in zip(r[:6],x))+r[6])%p for r in rows]
    bad=sorted(i for i,x,y in S if enc(x)!=y); assert len(bad)==d['sample_faults']
    prev=c['initial_feedback']; out=''
    for blk in c['blocks']:
        y=canon(blk)
        z=solve_mod([r[:6] for r in rows],[(a-r[6])%p for r,a in zip(rows,y)],p)[0]
        out+=''.join(c['alphabet'][(a-b)%p] for a,b in zip(z,prev)); prev=y
    crc=int(c['crc32'])
    for s in (out,out.rstrip(c['alphabet'][0])):
        for cut in range(0,8):
            t=s[:len(s)-cut]
            if zlib.crc32(t.encode())==crc: return t+'|'+','.join(bad)
    raise AssertionError(out)

@reg('Sable Grammar: Fractured Dialects')
def sable(obs,q):
    import re
    from collections import Counter, defaultdict
    d=obs['parallel-corpus.json']
    tense={'um':'present','ak':'past','es':'future'}; num={'il':'one','or':'many'}
    def parse(u):
        S=O=V=None
        for w in u.split():
            m=re.fullmatch(r'(qu|za)(.+)(il|or)',w)
            if m:
                if m[1]=='qu': assert S is None; S=(m[2],num[m[3]])
                else: assert O is None; O=(m[2],num[m[3]])
            else:
                m=re.fullmatch(r'(.+)(um|ak|es)',w); assert m and V is None,w; V=(m[1],tense[m[2]])
        return S,V,O
    nd=defaultdict(Counter); vd=defaultdict(Counter)
    for e in d['examples']:
        g=e['gloss']; S,V,O=parse(e['utterance'])
        assert S[1]==g[1] and O[1]==g[4] and V[1]==g[5],(e,S,V,O)
        for st,gl,n in ((S[0],g[0],g[1]),(O[0],g[3],g[4])):
            if gl!='?': nd[st][gl]+=1
        if g[2]!='?': vd[V[0]][g[2]]+=1
    assert all(len(c)==1 for c in nd.values()) and all(len(c)==1 for c in vd.values()),'ambiguous'
    nd={k:next(iter(c)) for k,c in nd.items()}; vd={k:next(iter(c)) for k,c in vd.items()}
    out=[]; unk=[]
    for u in d['queries']:
        u=u if isinstance(u,str) else u['utterance']
        S,V,O=parse(u)
        for st,tab in ((S[0],nd),(O[0],nd),(V[0],vd)):
            if st not in tab: unk.append((u,st))
        if not unk: out.append('-'.join([nd[S[0]],S[1],vd[V[0]],nd[O[0]],O[1],V[1]]))
    assert not unk,(unk,nd,vd)
    ans='|'.join(out).lower(); check_sha(d,ans); return ans

@reg('Hidden Dendrite')
def dendrite(obs,q):
    from collections import Counter
    d=obs['echo-ranges.json']; h={}
    for a,b,v in d['replicates']: h.setdefault(frozenset((a,b)),[]).append(v)
    dist={k:Counter(v).most_common(1)[0][0] for k,v in h.items()}
    cl={x:{x} for x in d['leaves']}; out=[]
    for pair,v in sorted(dist.items(),key=lambda kv:kv[1]):
        a,b=sorted(pair)
        if cl[a] is not cl[b]:
            m=cl[a]|cl[b]
            for x in m: cl[x]=m
            out.append('%d:%s'%(v,','.join(sorted(m))))
    assert len(out)==len(d['leaves'])-1
    ans=';'.join(out); check_sha(d,ans); return ans

@reg('Parity Cathedral: Twin Choirs')
def cathedral(obs,q):
    from sympy import sqrt_mod
    d=obs['paired-shares.json']; p=d['modulus']; deg=d['degree_each']; e=d['bad_pairs']
    rows=[(r['x'],r['unordered_pair']) for r in d['rows'] if r['unordered_pair']]
    S=bw([(x,sum(v)%p) for x,v in rows],deg,e,p)
    P=bw([(x,v[0]*v[1]%p) for x,v in rows],2*deg,e,p)
    D=[0]*(2*deg+1)
    for i,a in enumerate(S):
        for j,c in enumerate(S): D[i+j]=(D[i+j]+a*c)%p
    D=trim([(u-4*v)%p for u,v in zip(D,P)])
    m=(len(D)-1)//2; R=[0]*(m+1); R[m]=sqrt_mod(D[-1],p); inv=pow(2*R[m],-1,p)
    for k in range(m-1,-1,-1):
        s=sum(R[i]*R[m+k-i] for i in range(k+1,m)); R[k]=(D[m+k]-s)*inv%p
    R+=[0]*(deg+1-len(R)); h=pow(2,-1,p)
    f1=[(a+r)*h%p for a,r in zip(S,R)]; f2=[(a-r)*h%p for a,r in zip(S,R)]
    bad=sorted(x for x,v in rows if sorted((peval(f1,x,p),peval(f2,x,p)))!=sorted(v))
    assert len(bad)==e
    lo,hi=sorted([f1,f2]); ans=csv(lo)+'|'+csv(hi)+'|'+csv(bad); check_sha(d,ans); return ans

@reg('Circular Multiplication')
def circmul(obs,q):
    d=obs['observations.json']; p=d['p']; P=d['probes']; n=len(P[0][0])
    mat=lambda x:[[x[(i-j)%n] for j in range(n)] for i in range(n)]
    best=None
    for x,y in P:
        r=solve_mod(mat(x),y,p)
        if not r or r[1]: continue
        k=r[0]; sc=sum([sum(a*b for a,b in zip(row,k))%p for row in mat(x2)]==y2 for x2,y2 in P)
        if not best or sc>best[0]: best=(sc,k)
    K=mat(best[1]); out=[]
    for blk in d['target']: out+=solve_mod(K,blk,p)[0]
    ans=bytes(out).rstrip(b'\0').decode(); check_sha(d,ans); return ans

@reg('Trellis Echo')
def trellis(obs,q):
    import zlib
    d=obs['capture.json']; T=obs['known-experiments.json']['training']
    par=[bin(i).count('1')&1 for i in range(32)]
    X=[];Y=[[],[],[]]
    for e in T:
        h=0
        for i,c in enumerate(e['input']):
            x=(h<<1)|int(c); X.append(x); h=x&15
            for k in range(3): Y[k].append(int(e['output'][3*i+k]))
    ch=[max((sum(par[x&m]^s==y for x,y in zip(X,Y[k])),m,s) for m in range(1,32) for s in (0,1))[1:] for k in range(3)]
    R=[int(c) for c in d['encoded']]; N=len(R)//3
    cost=[0]+[10**9]*15; back=[]
    for t in range(N):
        new=[10**9]*16; bk=[None]*16
        for h in range(16):
            for b in (0,1):
                x=(h<<1)|b; ns=x&15
                c=cost[h]+sum((par[x&m]^s)!=R[3*t+k] for k,(m,s) in enumerate(ch))
                if c<new[ns]: new[ns]=c; bk[ns]=(h,b)
        cost=new; back.append(bk)
    s=0; bits=[]
    for bk in reversed(back): s,b=bk[s]; bits.append(b)
    bits=bits[::-1][:-int(d['tail_bits'])]
    data=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,len(bits),8))
    assert zlib.crc32(data[:-4])==int.from_bytes(data[-4:],'big')
    ans=data[:-4].decode()+'|'+csv(m for m,s in ch)+'|'+''.join(str(s) for m,s in ch); check_sha(d,ans); return ans

@reg('Overlapping Export')
def overlap(obs,q):
    d=obs['observations.json']; src={}
    for start,rot,fr in d['records']:
        o=fr[-rot:]+fr[:-rot] if rot else fr
        for i,v in enumerate(o): assert src.setdefault((start+i)%101,v)==v,'conflict'
    ans=csv(src[i] for i in d['indices']); check_sha(d,ans); return ans

def noisy_parity(F,Y,dim,maxerr,rng,trials=200000):
    for _ in range(trials):
        piv={}
        for i in rng.sample(range(len(F)),len(F)):
            m,r=F[i],Y[i]
            while m:
                h=m.bit_length()-1
                if h in piv: m^=piv[h][0]; r^=piv[h][1]
                else: piv[h]=(m,r); break
            if len(piv)==dim: break
        sol=0
        for h in sorted(piv):
            m,r=piv[h]; sol|=(r^(bin(m&sol&~(1<<h)).count('1')&1))<<h
        if sum((bin(f&sol).count('1')&1)!=y for f,y in zip(F,Y))<=maxerr: return sol
    raise AssertionError('noisy parity')

@reg('Binary Lattice')
def lattice(obs,q):
    d=obs['binary-calibration.json']; w=d['width']; T=d['traces']; rng=random.Random(1)
    F=[x|1<<w for x,y in T]
    S=[noisy_parity(F,[(y>>j)&1 for x,y in T],w+1,d['max_faults_per_output_bit'],rng) for j in range(w)]
    out=[]
    for y in d['capture']:
        r=solve_mod([[(S[j]>>i)&1 for i in range(w)] for j in range(w)],[((y>>j)^(S[j]>>w))&1 for j in range(w)],2)
        assert r and not r[1]
        out.append('%05x'%sum(b<<i for i,b in enumerate(r[0])))
    ans=','.join(out); check_sha(d,ans); return ans

@reg('Glass Orchard: False Plates')
def orchard(obs,q):
    import zlib, struct
    c=obs['plate-card.json']
    def bmp(o):
        b=raw(o); off=struct.unpack('<I',b[10:14])[0]; w,h=struct.unpack('<ii',b[18:26]); s=(w*3+3)//4*4
        a=np.frombuffer(b[off:off+s*abs(h)],np.uint8).reshape(abs(h),s)[:,:w*3].reshape(abs(h),w,3).astype(int)
        return a if h<0 else a[::-1]
    frames=[]
    for n in range(4):
        E=bmp(obs['plate-%d-exposed.bmp'%n]); R=bmp(obs['plate-%d-reference.bmp'%n])
        H,W,_=R.shape
        pos=[np.argwhere((R==col).all(2)).tolist() for col in c['fiducial_bgr']]
        setx,sety=set(map(tuple,pos[1])),set(map(tuple,pos[2]))
        for oy,ox in pos[0]:
            for xy,xx in setx:
                ex=(xx-ox,xy-oy)
                if (ex[0]!=0)==(ex[1]!=0): continue
                for ey in ((-ex[1],ex[0]),(ex[1],-ex[0])):
                    if (oy+ey[1],ox+ey[0]) not in sety: continue
                    pts=[(ox+x*ex[0]+y*ey[0],oy+x*ex[1]+y*ey[1],x,y) for y in range(1,16) for x in range(1,16)]
                    if not all(0<=px<W and 0<=py<H for px,py,_,_ in pts): continue
                    for off in range(3):
                        bits=[int(E[py,px,(x+2*y+off)%3]^R[py,px,(x+2*y+off)%3])&1 for px,py,x,y in pts]
                        fr=bytes(int(''.join(map(str,bits[i:i+8])),2) for i in range(0,26*8,8))
                        if fr[1]==20 and fr[0]<3 and zlib.crc32(fr[:22])==int.from_bytes(fr[22:26],'big'): frames.append(fr)
    frames=list(dict.fromkeys(frames))
    for t in itertools.permutations(frames,3):
        if [f[0] for f in t]==[0,1,2]:
            msg=b''.join(f[2:22] for f in t)
            if zlib.crc32(msg)==c['combined_crc32']: return msg.decode()
    raise AssertionError((len(frames),frames))

@reg('Unglossed Register')
def lexicon(obs,q):
    import zlib
    d=next(v for k,v in obs.items() if k.startswith('compound')); ex=[(e['gloss'],e['encoded']) for e in d['examples']]
    syms=d.get('symbols') or sorted({c for g,_ in ex for c in g})
    def clash(a,b): return a.startswith(b) or b.startswith(a)
    def splits(g,s,M):
        def rec(i,p,new):
            if i==len(g):
                if p==len(s): yield new
                return
            ch=g[i]; w=new.get(ch) or M.get(ch)
            if w:
                if s.startswith(w,p): yield from rec(i+1,p+len(w),new)
                return
            for L in (2,3,4):
                w=s[p:p+L]
                if len(w)==L and not any(clash(w,v) for v in M.values()) and not any(clash(w,v) for v in new.values()):
                    yield from rec(i+1,p+L,{**new,ch:w})
        yield from rec(0,0,{})
    sols=[]
    def search(M,todo):
        if len(sols)>0: return
        best=None
        for k in todo:
            o=list(splits(*ex[k],M))
            if not o: return
            if best is None or len(o)<len(best[1]): best=(k,o)
            if len(o)==1: break
        if best is None: sols.append(M); return
        k,o=best
        for new in o:
            search({**M,**new},[t for t in todo if t!=k])
    search({},list(range(len(ex))))
    M=sols[0]
    long=next(v for k,v in d.items() if isinstance(v,str) and len(v)>100) if any(isinstance(v,str) and len(v)>100 for v in d.values()) else d
    inv={v:k for k,v in M.items()}
    def find(x):
        if isinstance(x,str) and len(x)>60: return x
        if isinstance(x,dict):
            for v in x.values():
                r=find(v)
                if r: return r
    enc=None
    for k,v in d.items():
        if k!='examples' and find(v): enc=find(v)
    if enc is None:
        for k,v in obs.items():
            if not k.startswith('compound') and find(v): enc=find(v)
    i=0; out=''
    while i<len(enc):
        w=next(enc[i:i+L] for L in (2,3,4) if enc[i:i+L] in inv); out+=inv[w]; i+=len(w)
    order=d.get('alphabet') or d.get('symbol_order') or d.get('symbols')
    ans=out+'|'+','.join(M[c] for c in order); check_sha(d,ans); return ans

@reg('Circular Bloom: Repeated Islands')
def bloom(obs,q):
    from collections import Counter
    d=obs['short-reads.json']; k=d['k']; N=d['length']; tr=str.maketrans('ACGT','TGCA')
    rc=lambda s:s.translate(tr)[::-1]; can=lambda s:min(s,rc(s))
    cnt=Counter(can(r) for r in d['reads'])
    mult={s:round(c/d['nominal_depth']) for s,c in cnt.items() if round(c/d['nominal_depth'])>0}
    assert sum(mult.values())==N,(sum(mult.values()),N)
    br=obs['paired-reads.json']['bridges']
    def check(seq):
        s=seq+seq[:200]
        pos={}
        for i in range(N): pos.setdefault(s[i:i+k],[]).append(i)
        def has(a,b,dist): return any(s[i+dist:i+dist+k]==b for i in pos.get(a,()))
        return all(has(p['left'],p['right'],p['start_distance']) or has(rc(p['right']),rc(p['left']),p['start_distance']) for p in br)
    anchor=d['anchor']; rem=dict(mult); rem[can(anchor)]-=1
    seq=list(anchor); found=[]; used=[]; steps=0
    def options():
        tail=''.join(seq[-(k-1):])
        return [b for b in 'ACGT' if rem.get(can(tail+b),0)>0]
    stack=[options()]
    while stack and steps<20000000:
        steps+=1
        windows=len(seq)-k+1
        if windows==N:
            s=''.join(seq)
            if s[N:]==s[:k-1] and check(s[:N]):
                found.append(s[:N])
                found=list(dict.fromkeys(found))
                if len(found)>1: break
            stack.pop()
        elif stack[-1]:
            b=stack[-1].pop(); seq.append(b); c=can(''.join(seq[-k:])); rem[c]-=1; used.append(c); stack.append(options()); continue
        else: stack.pop()
        if used: rem[used.pop()]+=1; seq.pop()
    assert len(found)==1,(len(found),steps)
    return found[0]

@reg('Scarred Inscription')
def scarred(obs,q):
    import zlib
    d=obs['inscriptions.json']; A=d['alphabet']; n=d['original_length']
    def within2(a,b):
        prev=list(range(len(b)+1))
        for i,x in enumerate(a,1):
            cur=[i]
            for j,y in enumerate(b,1): cur.append(min(cur[-1]+1,prev[j]+1,prev[j-1]+(x!=y)))
            prev=cur
        return prev[-1]<=2
    out={}
    for r in d['records']:
        hit=None
        for c in sorted(r['copies'],key=lambda c:-len(c)):
            if len(c)==n+1: bases=(c[:i]+c[i+1:] for i in range(n+1))
            else: bases=(c[:i]+a+c[i:] for i in range(n) for a in A)
            seen=set()
            for b in bases:
                if b in seen: continue
                seen.add(b); bb=bytearray(b.encode())
                for i in range(n):
                    o=bb[i]
                    for a in A.encode():
                        bb[i]=a
                        if zlib.crc32(bb)==r['crc32']:
                            s=bb.decode()
                            if all(within2(s,x) for x in r['copies']): hit=s
                    bb[i]=o
                    if hit: break
                if hit: break
            if hit: break
        assert hit,r['index']
        out[r['index']]=hit
    ans=''.join(out[i] for i in sorted(out)); check_sha(d,ans); return ans

@reg('Differential Phase')
def diffphase(obs,q):
    d=obs['observations.json']; L=d['block_samples']; k=d['bin']
    def incs(x):
        ph=[np.angle(np.dot(np.array(x[i:i+L],float),np.exp(-2j*np.pi*k*np.arange(L)/L))) for i in range(0,len(x),L)]
        return [int(round((b-a)/(np.pi/2)))%4 for a,b in zip(ph,ph[1:])]
    pi=incs(d['pilot']); T=d['pilot_text']; m={}
    for i,v in enumerate(pi,1): assert m.setdefault(v,T[i])==T[i],'mapping'
    s=''.join(m[v] for v in incs(d['target']))
    ans=bytes(int(s[i:i+4],4) for i in range(0,len(s),4)).decode(); check_sha(d,ans); return ans

@reg('Drift Register')
def drift(obs,q):
    from collections import Counter
    d=obs['clock-register.json']; C={}; need=d['bad_per_device']; P={}
    for r in d['calibration']: C.setdefault(r['device'],[]).append((r['reference'],r['raw']))
    for dev,rows in C.items():
        hits=[]
        for g in d['gain_options']:
            for p in range(d['step_period_bounds'][0],d['step_period_bounds'][1]+1):
                b,n=Counter(y-g*t-t//p for t,y in rows).most_common(1)[0]
                if n>=len(rows)-need and d['bias_bounds'][0]<=b<=d['bias_bounds'][1]: hits.append((n,g,b,p))
        hits.sort(reverse=True); assert hits and (len(hits)==1 or hits[0][0]>hits[1][0]),hits
        P[dev]=hits[0][1:]
    ev=[]
    for e in d['events']:
        g,b,p=P[e['device']]; t0=(e['raw']-b)*p//(g*p+1)
        ts=[t for t in range(t0-5,t0+6) if g*t+b+t//p==e['raw']]
        assert len(ts)==1; ev.append((ts[0],e['id']))
    ans=','.join(i for t,i in sorted(ev))+'|'+';'.join('%s:%d,%d,%d'%((dev,)+P[dev]) for dev in sorted(P)); check_sha(d,ans); return ans

@reg('State Bus')
def statebus(obs,q):
    d=obs['observations.json']; out={}
    for s,i,o,n in d['probes']: out[s,o]=(i,n)
    s=0; r=''
    for o in d['target']: i,s=out[s,o]; r+=str(i)
    check_sha(d,r); return r

@reg('Congruence Matrix')
def congruence(obs,q):
    d=obs['observations.json']; M=1; X=[0]*5
    for t in d['tables']:
        p=t['p']; R=t['rows']
        for sub in itertools.combinations(R,5):
            s=solve_mod([r[:5] for r in sub],[r[5] for r in sub],p)
            if s and not s[1] and sum((sum(a*x for a,x in zip(r,s[0]))-r[5])%p==0 for r in R)>=len(R)-3: break
        else: raise AssertionError(p)
        X=[x+M*((v-x)*pow(M,-1,p)%p) for x,v in zip(X,s[0])]; M*=p
    ans=csv(X); check_sha(d,ans); return ans

@reg('Network Projection')
def network(obs,q):
    d=obs['network.json']; V=d['nodes']; n=len(V); L=d['label_calibration']
    perm=[]
    for j in range(n):
        perm.append(max((sum(b[j]==a[i] for a,b in L),i) for i in range(n))[1])
    assert len(set(perm))==n
    m=cp_model.CpModel()
    E={(i,j):m.new_bool_var('') for i,j in itertools.combinations(range(n),2)}
    e=lambda i,j:E[min(i,j),max(i,j)]
    allok=[]
    for slot,v in enumerate(perm):
        ok=[]
        for t in d['probe_tests']:
            b=m.new_bool_var('')
            m.add(sum(t['probe'][u]*e(v,u) for u in range(n) if u!=v)==t['measured'][slot]).only_enforce_if(b); ok.append(b)
        m.add(sum(ok)>=len(ok)-d['max_corrupt_per_channel']); allok+=ok
    m.maximize(sum(allok))
    val=cpsolve(m,list(E.values()))
    ans=','.join(sorted('%s>%s'%(V[i],V[j]) for (i,j),x in zip(E,val) if x))+'|'+csv(perm); check_sha(d,ans); return ans

@reg('Sheared Codebook')
def sheared(obs,q):
    import zlib
    d=obs['codebook-calibration.json']; c=obs['capture.json']
    def enc(n):
        w=[0]*7
        for k,pos in enumerate((2,4,5,6)): w[pos]=(n>>(3-k))&1
        for p in (1,2,4):
            w[p-1]=sum(w[i] for i in range(7) if (i+1)&p and i!=p-1)&1
        return w
    T=d['training']; T2=[(enc(n),o) for n,o in T]
    sel=[max((sum(w[i]^s==o[j] for w,o in T2),i,s) for i in range(7) for s in (0,1))[1:] for j in range(7)]
    assert len({i for i,s in sel})==7
    N=c['word_count']; bits=c['bits']; tag={t['tag']:t['actual_plane'] for t in d['plane_tags']}
    obsw=[[0]*7 for _ in range(N)]
    for k,t in enumerate(c['planes']):
        for w in range(N): obsw[w][tag[t]]=int(bits[k*N+w])
    nib=[]
    for o in obsw:
        w=[0]*7
        for j,(i,s) in enumerate(sel): w[i]=o[j]^s
        syn=0
        for i in range(7):
            if w[i]: syn^=i+1
        if syn: w[syn-1]^=1
        nib.append(w[2]<<3|w[4]<<2|w[5]<<1|w[6])
    data=bytes(a<<4|b for a,b in zip(nib[::2],nib[1::2]))
    assert zlib.crc32(data[:-4])==int.from_bytes(data[-4:],'big')
    ans=data[:-4].decode()+'|'+csv(i for i,s in sel)+'|'+''.join(str(s) for i,s in sel); check_sha(d,ans); return ans

@reg('Ghost Instrument: Coupled Sensors')
def ghost2(obs,q):
    c=obs['calibration.json']; A=obs['instrument-a.json']; B=obs['instrument-b.json']; rng=random.Random(1)
    FP=c['feature_pairs']; perm=[max((sum(e['sensor_b'][j]==e['canonical'][i] for e in FP),i) for i in range(8))[1] for j in range(8)]
    assert len(set(perm))==8
    q_=c['quantum']
    sc=sorted(((sum((g*r['level']+b)//q_*q_==r['reading'] for r in c['gain_calibration']),g,b) for g in c['gain_options'] for b in range(c['bias_bounds'][0],c['bias_bounds'][1]+1)),reverse=True)
    gains=[(g,b) for n,g,b in sc if n==sc[0][0]]
    RA=A['rows']; X=np.array([[1]+r['features'] for r in RA],float); y=np.array([r['reading'] for r in RA],float)
    models=[]
    for _ in range(400000):
        s=rng.sample(range(len(RA)),9)
        try: m=np.linalg.solve(X[s],y[s])
        except np.linalg.LinAlgError: continue
        mr=np.round(m)
        if np.abs(m-mr).max()<1e-6 and np.abs(mr).max()<=27 and (np.abs(X@mr-y)<0.5).sum()>=12:
            t=tuple(int(v) for v in mr)
            if t not in models: models.append(t)
    RB=B['rows']; XB=[]
    for r in RB:
        x=[0]*8
        for j,i in enumerate(perm): x[i]=r['features'][j]
        XB.append([1]+x)
    XB=np.array(XB); hits=[]
    for m in models:
        for g,b in gains:
            pred=np.floor_divide(g*(XB@np.array(m))+b,q_)*q_
            badB=[r['id'] for r,v in zip(RB,pred) if v!=r['reading']]
            badA=[r['id'] for r,v,yy in zip(RA,X@np.array(m),y) if abs(v-yy)>0.5]
            if len(badA)==A['bad_count'] and len(badB)==B['bad_count']: hits.append((m,g,b,sorted(badA+badB)))
    assert hits,(len(models),gains)
    res=[csv(m)+'|'+csv(perm)+'|%d,%d|'%(g,b)+','.join(bad) for m,g,b,bad in hits]
    return res if len(res)>1 else res[0]

@reg('Stripe Morgue')
def morgue(obs,q):
    import zlib, struct
    c=obs['rack-card.json']; p=c['field']; deg=c['degree']; G={}
    for k,v in obs.items():
        if not k.startswith('shards/'): continue
        b=raw(v); G.setdefault(b[:10],[]).append((k.split('/')[1][:-4],b[10],struct.unpack('>20H',b[11:51])))
    chunks={}; bad=[]
    for tag,sh in G.items():
        cols=[bw([(x,v[j]) for _,x,v in sh],deg,c['corrupt_per_group'],p) for j in range(c['value_columns'])]
        for name,x,v in sh:
            if any(peval(cols[j],x,p)!=v[j] for j in range(c['value_columns'])): bad.append(name)
        frame=bytes(cols[j][r] for r in range(deg+1) for j in range(c['value_columns']))
        idx,ln=frame[0],frame[1]
        assert zlib.crc32(frame[:2+ln])==int.from_bytes(frame[2+ln:6+ln],'big')
        chunks[idx]=frame[2:2+ln].decode()
    ans=''.join(chunks[i] for i in sorted(chunks))+'|'+','.join(sorted(bad)); check_sha(c,ans); return ans


@reg('Anonymous Scans')
def anon_scans(obs, q):
    import json, itertools
    from collections import Counter
    d = obs['clouds.json']
    j = lambda v: json.loads(v) if isinstance(v, str) else v
    G = j(d['global']); out = []
    for s in j(d['scans']):
        P = s['points']; hits = []
        for perm in itertools.permutations(range(3)):
            for sg in itertools.product((1, -1), repeat=3):
                T = [(sg[0]*p[perm[0]], sg[1]*p[perm[1]], sg[2]*p[perm[2]]) for p in P]
                C = Counter((g[0]-t[0], g[1]-t[1], g[2]-t[2]) for g in G for t in T)
                for tr, n in C.items():
                    if n >= d['matching_points']:
                        hits.append(list(perm) + list(sg) + list(tr))
        assert len(hits) == 1, hits
        out.append((s['id'], hits[0]))
    return ';'.join(i + ':' + ','.join(map(str, h)) for i, h in sorted(out))


@reg('Postfix Scriptorium')
def postfix(obs, q):
    import json, itertools, zlib
    d = obs['experiments.json']
    j = lambda v: json.loads(v) if isinstance(v, str) else v
    F = {'ADD': lambda a, b: (a+b) % 256, 'SUB': lambda a, b: (a-b) % 256, 'MUL': lambda a, b: (a*b) % 256,
         'XOR': lambda a, b: a ^ b, 'ROL': lambda a, b: ((a << (b % 8)) | (a >> (8 - b % 8))) & 255,
         'MIX': lambda a, b: (3*a+5*b) % 256}
    ops = j(d['operators']); cal = j(d['calibration']); prog = j(d['program']); res = []
    def ev(e, m):
        st = []
        for t in e:
            if isinstance(t, str):
                b = st.pop(); a = st.pop(); st.append(F[m[t]](a, b))
            else:
                st.append(t)
        return st[-1]
    for names in itertools.permutations(F):
        m = dict(zip(ops, names))
        if sum(ev(c['expression'], m) != c['result'] for c in cal) == d['faults']:
            msg = bytes(ev(e, m) for e in prog)
            if zlib.crc32(msg) == d['crc32']:
                res.append(msg.decode() + '|' + ','.join(f'{t}:{m[t]}' for t in sorted(m)))
    assert len(res) == 1, res
    return res[0]
